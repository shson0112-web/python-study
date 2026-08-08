import random

class 숫자게임:
    def __init__(self):
        self.정답 = random.randint(1, 100)
        self.횟수 = 0

    def 추측(self, 입력):
        self.횟수 = self.횟수 + 1
        if 입력 > self.정답:
            print("너무 커")
        elif 입력 < self.정답:
            print("너무 작아")
        else:
            print("정답!", self.횟수, "번 만에 맞혔어")
            return True     # 맞혔으면 True 돌려줌
        return False        # 아직이면 False

# 게임 하나 만들기
게임 = 숫자게임()

while True:
    입력 = int(input("숫자를 입력해 (1~100): "))
    끝 = 게임.추측(입력)
    if 끝 == True:
        break