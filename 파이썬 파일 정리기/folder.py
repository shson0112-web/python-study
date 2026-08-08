import os

if os.path.exists("이미지"):
    print("이미지 폴더는 이미 있음")
else:
    os.mkdir("이미지")
    print("이미지 폴더 새로 만듦")

if os.path.exists("파이썬"):
    print("파이썬 폴더는 이미 있음")
else:
    os.mkdir("파이썬")
    print("파이썬 폴더 새로 만듦")
