import os

대상 = "C:/Users/shson2001/Desktop/연습장 2"

폴더표 = {
    ".jpg": "이미지",
    ".py": "파이썬",
    ".txt": "문서"
}

def 옮기기(파일, 폴더):
    폴더경로 = os.path.join(대상, 폴더)
    if not os.path.exists(폴더경로):
        os.mkdir(폴더경로)
    front, ext = os.path.splitext(파일)
    new_name = 파일
    count = 1
    while os.path.exists(os.path.join(폴더경로, new_name)):
        new_name = front + "_" + str(count) + ext
        count = count + 1
    os.rename(os.path.join(대상, 파일), os.path.join(폴더경로, new_name))
    return new_name

files = os.listdir(대상)

개수 = 0

for name in files:
    if name == "practice.py":
        continue
    if os.path.isfile(os.path.join(대상, name)):
        front, ext = os.path.splitext(name)
        폴더 = 폴더표.get(ext)          # 표에 있으면 폴더 이름, 없으면 None
        if 폴더 == None:               # 표에 없는 확장자면
            continue                   # 건너뛰기
        최종이름 = 옮기기(name, 폴더)
        print(name, "→", 폴더 + "/" + 최종이름)
        개수 = 개수 + 1

print("총", 개수, "개 정리 완료")