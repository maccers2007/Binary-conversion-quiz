from flask import Flask, request, render_template_string, session, redirect, url_for
import random
import json
import os
from Main import BinaryQuestion, FloatingPointQuestion, Leaderboard

app = Flask(__name__)
app.secret_key = 'change-this-to-something-secret'

QUIZ_USERS_CREDENTIALS_FILE = 'users.json'


def load_quiz_user_credentials():
    if os.path.exists(QUIZ_USERS_CREDENTIALS_FILE):
        with open(QUIZ_USERS_CREDENTIALS_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_quiz_user_credentials(user_credentials):
    with open(QUIZ_USERS_CREDENTIALS_FILE, 'w') as f:
        json.dump(user_credentials, f)


HOME_TPL = """<!doctype html><title>Quiz Login</title>
<style>
  body { text-align: center; font-family: sans-serif; }
  h1 { font-size: 2.5em; margin-bottom: 0.5em; }
  form { margin-top: 1em; }
  label { font-size: 1.2em; }
  .form-container { display: inline-block; text-align: left; margin: 1em; }
</style>
<h1>Welcome to the Quiz</h1>
{% if not session.get('username') %}
<div class="form-container">
  <h2>Login</h2>
  <form method=post action="{{ url_for('authenticate_quiz_user') }}">
  <label>Username: <input name=username required></label><br>
  <label>Password: <input name=password type=password required></label><br>
  <button type=submit>Login</button>
</form>
</div>
<div class="form-container">
  <h2>Register</h2>
  <form method=post action="{{ url_for('register_quiz_user') }}">
  <label>Username: <input name=username required></label><br>
  <label>Password: <input name=password type=password required></label><br>
  <button type=submit>Register</button>
</form>
</div>
{% if error %}<p style="color: red;">{{ error }}</p>{% endif %}
{% else %}
<p>You are logged in as {{ session.username }}. <a href="{{ url_for('display_quiz_leaderboard') }}">See leaderboard</a></p>
<p><a href="{{ url_for('start_new_quiz_session') }}">New Quiz</a> | <a href="{{ url_for('logout_quiz_user') }}">Logout</a></p>
{% endif %}
"""

QUESTION_TPL = """<!doctype html><title>Quiz question</title>
<style>
  body { text-align: center; font-family: sans-serif; }
  h1 { font-size: 2.5em; margin-bottom: 0.5em; }
  pre { font-size: 1.5em; display: inline-block; text-align: left; }
  form { margin-top: 1em; }
</style>
<h1>Question {{ session.qnum }}/5</h1>
<pre>{{ prompt }}</pre>
<form method=post>
  <input name=answer autofocus required>
  <button type=submit>Submit</button>
</form>
{% if result is not none %}<p>{{ result }}</p>{% endif %}
"""

LEADER_TPL = """<!doctype html><title>Leaderboard</title>
<style>
  body { text-align: center; font-family: sans-serif; }
  h1 { font-size: 2.5em; margin-bottom: 0.5em; }
  ol { display: inline-block; text-align: left; }
</style>
<h1>Leaderboard</h1>
<ol>
{% for name,score in scores %}
  <li>{{ name }} – {{ score }}</li>
{% endfor %}
</ol>
<p><a href="{{ url_for('quiz_home') }}">Home</a></p>
"""

quiz_leaderboard = Leaderboard("leaderboard.txt")


@app.route('/', methods=['GET', 'POST'])
def quiz_home():
    return render_template_string(HOME_TPL, error=None)


@app.route('/login', methods=['POST'])
def authenticate_quiz_user():
    username = request.form['username']
    password = request.form['password']
    user_credentials = load_quiz_user_credentials()

    if username in user_credentials and user_credentials[username] == password:
        session.clear()
        session['username'] = username
        session['name'] = username
        session['score'] = 0
        session['qnum'] = 0
        return redirect(url_for('handle_quiz_question'))
    else:
        return render_template_string(HOME_TPL, error="Invalid username or password")


@app.route('/register', methods=['POST'])
def register_quiz_user():
    username = request.form['username']
    password = request.form['password']
    user_credentials = load_quiz_user_credentials()

    if username in user_credentials:
        return render_template_string(HOME_TPL, error="Username already exists")

    user_credentials[username] = password
    save_quiz_user_credentials(user_credentials)

    session.clear()
    session['username'] = username
    session['name'] = username
    session['score'] = 0
    session['qnum'] = 0
    return redirect(url_for('handle_quiz_question'))


@app.route('/logout')
def logout_quiz_user():
    session.clear()
    return redirect(url_for('quiz_home'))


@app.route('/new_quiz')
def start_new_quiz_session():
    if 'username' in session:
        session['score'] = 0
        session['qnum'] = 0
        session.pop('quiz_saved', None)

    return redirect(url_for('handle_quiz_question'))


@app.route('/question', methods=['GET', 'POST'])
def handle_quiz_question():
    if 'username' not in session:
        return redirect(url_for('quiz_home'))

    if request.method == 'POST' and 'current' in session:
        data = session['current']

        if data['type'] == 'BinaryQuestion':
            q = BinaryQuestion()
            q.bits = data['bits']
            q.number = data['number']
            q.binary = data['binary']
            q.question_type = data['question_type']
        else:
            q = FloatingPointQuestion()
            q.exponent = data['exponent']
            q.mantissa = data['mantissa']
            q.correct = data['correct']

        answer = request.form['answer']
        ok = q.evaluate(answer)

        if ok:
            session['score'] = session['score'] + 1
            result = 'Correct!'
        else:
            result = 'Incorrect, correct answer is ' + getattr(q, 'correct_answer', '')

        session['last_result'] = result
        session.pop('current', None)
        return redirect(url_for('handle_quiz_question'))

    if session.get('qnum', 0) >= 5:
        if not session.get('quiz_saved', False):
            quiz_leaderboard.save_score(session['name'], session['score'])
            session['quiz_saved'] = True

        final = "Quiz complete! Your score: " + str(session['score']) + "/5"
        return render_template_string(
            "<p>{{ final }}</p><p><a href='{{ url_for('quiz_home') }}'>Home</a></p>",
            final=final
        )

    q = random.choice([BinaryQuestion(), FloatingPointQuestion()])

    session['current'] = {
        'type': q.__class__.__name__,
        'bits': getattr(q, 'bits', None),
        'number': getattr(q, 'number', None),
        'binary': getattr(q, 'binary', None),
        'exponent': getattr(q, 'exponent', None),
        'mantissa': getattr(q, 'mantissa', None),
        'question_type': getattr(q, 'question_type', None),
        'correct_answer': getattr(q, 'correct_answer', None),
        'correct': getattr(q, 'correct', None)
    }

    session['qnum'] = session.get('qnum', 0) + 1
    prompt = q.get_prompt()
    result = session.pop('last_result', None)

    return render_template_string(QUESTION_TPL, prompt=prompt, result=result)


@app.route('/leaderboard')
def display_quiz_leaderboard():
    leaderboard_scores = quiz_leaderboard.get_scores()
    return render_template_string(LEADER_TPL, scores=leaderboard_scores)


if __name__ == '__main__':
    print("Starting Flask server on port 5001...")
    print("Access the quiz at: http://localhost:5001")
    app.run(debug=True, port=5001)