import random



class Player:
   def __init__(self, name):
       self.name = name
       self.score = 0

   def add_score(self):
       self.score = self.score + 1




class Question:
    def ask(self):
        pass

    def get_prompt(self):
        raise NotImplementedError

    def evaluate(self, answer):
        return self.ask()




class BinaryQuestion(Question):
    def __init__(self):
        self.bits = 8
        self.number = random.randint(-(2 ** (self.bits - 1)), (2 ** (self.bits - 1)) - 1)

        value = self.number & ((2 ** self.bits) - 1)
        self.binary = format(value, "0" + str(self.bits) + "b")

        self.question_type = random.choice(["dec_to_bin", "binary_to_dec"])

    def ask(self):
        if self.question_type == "dec_to_bin":
            print("Convert to two's-complement binary (" + str(self.bits) + "-bit): ", self.number)
            answer = input("Answer: ")
            return self.evaluate(answer)
        else:
            print("Convert from two's-complement binary (" + str(self.bits) + "-bit) to decimal: ", self.binary)
            answer = input("Answer: ")
            return self.evaluate(answer)

    def get_prompt(self):
        if self.question_type == "dec_to_bin":
            return "Convert to two's-complement binary (" + str(self.bits) + "-bit): " + str(self.number)
        else:
            return "Convert from two's-complement binary (" + str(self.bits) + "-bit) to decimal: " + self.binary

    def evaluate(self, answer):
        if self.question_type == "dec_to_bin":
            if answer == self.binary or answer.lstrip("0") == self.binary.lstrip("0"):
                return True
            else:
                self.correct_answer = self.binary
                return False
        else:
            try:
                if self.binary[0] == "1":
                    interpreted = int(self.binary, 2) - (2 ** len(self.binary))
                else:
                    interpreted = int(self.binary, 2)

                if answer == str(interpreted):
                    return True
            except ValueError:
                pass

            self.correct_answer = str(interpreted)
            return False




class FloatingPointQuestion(Question):
    def __init__(self):
        self.exponent = ""
        for i in range(4):
            self.exponent = self.exponent + str(random.randint(0, 1))

        self.mantissa = ""
        for i in range(8):
            self.mantissa = self.mantissa + str(random.randint(0, 1))

        self.correct = self.calculate_value()
        self.correct_answer = str(self.correct)

    def calculate_value(self):
        exponent_value = int(self.exponent, 2)

        if exponent_value >= 8:
            exponent_magnitude = exponent_value - 16
        else:
            exponent_magnitude = exponent_value

        mantissa_value = 1
        fraction = 0.5

        for bit in self.mantissa:
            if bit == "1":
                mantissa_value = mantissa_value + fraction
            fraction = fraction / 2

        value = mantissa_value * (2 ** exponent_magnitude)

        is_negative = int(self.exponent[0]) == 1
        if is_negative:
            value = value * -1

        return round(value, 4)

    def ask(self):
        print("convert this floating point number to decimal (normalized)")
        print("Exponent (binary):", self.exponent)

        normalised = "1." + self.mantissa
        print("Mantissa (normalized):", normalised)

        answer = input("Decimal value: ")

        try:
            if round(float(answer), 4) == self.correct:
                return True
        except ValueError:
            pass

        print("Incorrect! The correct answer is: ", self.correct)
        return False

    def get_prompt(self):
        return "Convert this floating point number to decimal (normalized)\n" + \
               "Exponent (binary): " + self.exponent + "\n" + \
               "Mantissa (normalized): 1." + self.mantissa

    def evaluate(self, answer):
        try:
            if round(float(answer), 4) == self.correct:
                return True
        except ValueError:
            pass

        self.correct_answer = str(self.correct)
        return False




class Leaderboard:
    def __init__(self, file_name):
        self.file_name = file_name

    def save_score(self, name, score):
        scores = {}

        try:
            with open(self.file_name, "r") as file:
                for line in file:
                    parts = line.strip().split(",")
                    existing_name = parts[0]
                    existing_score = parts[1]
                    scores[existing_name] = int(existing_score)
        except FileNotFoundError:
            pass

        if name not in scores or score > scores[name]:
            scores[name] = score

            with open(self.file_name, "w") as file:
                for player_name in scores:
                    file.write(player_name + "," + str(scores[player_name]) + "\n")

    def mergeSort(self, arr):
        if len(arr) <= 1:
            return arr

        mid = len(arr) // 2
        leftHalf = arr[:mid]
        rightHalf = arr[mid:]

        sortedLeft = self.mergeSort(leftHalf)
        sortedRight = self.mergeSort(rightHalf)

        return self.merge(sortedLeft, sortedRight)

    def merge(self, left, right):
        result = []
        i = 0
        j = 0

        while i < len(left) and j < len(right):
            if left[i][1] > right[j][1]:
                result.append(left[i])
                i += 1
            else:
                result.append(right[j])
                j += 1

        result.extend(left[i:])
        result.extend(right[j:])

        return result

    def get_scores(self):
        scores = []

        try:
            with open(self.file_name, "r") as file:
                for line in file:
                    parts = line.strip().split(",")
                    name = parts[0]
                    score = parts[1]
                    scores.append((name, int(score)))
        except FileNotFoundError:
            pass

        return self.mergeSort(scores)

    def show(self):
        scores = self.get_scores()
        print("Leaderboard:")
        for item in scores[:10]:
            print(item[0], item[1])




class Quiz:
    def __init__(self, player, leaderboard):
        self.player = player
        self.leaderboard = leaderboard

    def start(self):
        for i in range(5):
            question = random.choice([
                BinaryQuestion(),
                FloatingPointQuestion()
            ])

            if question.ask():
                print("Correct!")
                self.player.add_score()
            else:
                print("Incorrect!")

            print("Final Score: ", self.player.score)
            self.leaderboard.save_score(self.player.name, self.player.score)
