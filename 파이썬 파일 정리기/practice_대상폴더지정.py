import os

대상 = "C:/Users/shson2001/Desktop/연습장 2"   # 대상 변수는 이 코드에서 정리해야 할 대상이 되는 폴더 위치를 담고있어. 이것 덕분에 practice.py 와 위치가 다른 폴더도 정리 가능

def 옮기기(파일, 폴더):
    폴더경로 = os.path.join(대상, 폴더)   # os.path.join은 경로를 이어 붙인 결과(전체 경로)를 return 해서 돌려주는 함수이다.   
    if not os.path.exists(폴더경로):    # 정리해야 되는 폴더 내부에 정리용 폴더가 존재하지 않으면 생성해 주는 두 줄이다. not은 ture, false를 반대로 뒤집어 주는 역할이다.
        os.mkdir(폴더경로)
    front, ext = os.path.splitext(파일)
    new_name = 파일
    count = 1
    while os.path.exists(os.path.join(폴더경로, new_name)):   
        new_name = front + "_" + str(count) + ext
        count = count + 1
    os.rename(os.path.join(대상, 파일), os.path.join(폴더경로, new_name))  
    return new_name

files = os.listdir(대상)        # 정리 대상으로 지정된 폴더 내부의 파일들을 읽는다.      

개수 = 0    #for 함수 바깥에 두지 않으면 for 함수가 돌아가는 동안, 개수가 계속 0으로 업데이트 되어 개수 측정에 오류가 발생함.

for name in files:
    if name == "practice.py":
        continue
    if os.path.isfile(os.path.join(대상, name)):   # os.path.join으로 파일의 전체 경로를 지정해줘야 os.path.isfile 함수로 파일인지 확인 가능하다.
        if name.endswith(".jpg"):
            최종이름 = 옮기기(name, "이미지")
            print(name, "→ 이미지/" + 최종이름)
            개수 = 개수 + 1     # 총 몇 개 정리했는지 카운트 하는 역할.
        elif name.endswith(".py"):
            최종이름 = 옮기기(name, "파이썬")
            print(name, "→ 파이썬/" + 최종이름)
            개수 = 개수 + 1
        elif name.endswith(".txt"):
            최종이름 = 옮기기(name, "문서")
            print(name, "→ 문서/" + 최종이름)
            개수 = 개수 + 1

print("총", 개수, "개 정리 완료")   #for 안에 둔다면, 한개 정리할 때마다 이 메시지를 출력할것이고 마지막에 최종 개수를 출력하게 될것이다.