import os

def 옮기기(파일, 폴더): # def 는 내가 함수를 정의한 것. 이번에는 옮기기 함수를 정의함 나중에 옮기기 함수를 사용해 정리할 것임.
                      # 파일은 들어가는 파일명이고 폴더는 그 파일이 정리되어 들어갈 폴더명을 작성해 주면 되게 함수가 설계됨
    front, ext = os.path.splitext(파일)
    new_name = 파일
    count = 1
    while os.path.exists(폴더 + "/" + new_name):
        new_name = front + "_" + str(count) + ext
        count = count + 1
    os.rename(파일, 폴더 + "/" + new_name)
    return new_name # return으로 new_name 값을 함수 밖(부른 곳)으로 내보냄. 이게 없으면 최종이름엔 None이 담김.
files = os.listdir()

for name in files:
    if name == "practice.py":
        continue
    if os.path.isfile(name):
        if name.endswith(".jpg"):
            최종이름 = 옮기기(name, "이미지") # 옮기기 함수의 파일에 name이 담기고, 폴더에 "이미지" 가 담김, 
                                           # 최종이름에는 옮기기 함수에 할당된 new_name이 할당된다.
            print(name, "→ 이미지/" + 최종이름)
        elif name.endswith(".py"):
            최종이름 = 옮기기(name, "파이썬")
            print(name, "→ 파이썬/" + 최종이름) # 옮기기 함수를 정의해서 사용했기 때문에 여러가지 파일 형식에 빠르게 적용 가능