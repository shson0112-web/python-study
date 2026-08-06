import random

정답 = random.randint(1, 100)
횟수 = 0

while True:
    추측 = int(input("숫자를 입력해 (1~100): "))
    횟수 = 횟수 + 1
    if 추측 > 정답:
        print("너무 커")
    elif 추측 < 정답:
        print("너무 작아")
    else:
        print("정답! ", 횟수, "번 만에 맞혔어")
        break