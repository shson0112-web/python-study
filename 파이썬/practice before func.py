import os

files = os.listdir() #os.listdir() 는 폴더 내부의 파일, 폴더 목록을 가져와서 files 에 할당해준다.

for name in files: # files 안의 항목들을 하나씩 꺼내서 name에 할당하고 그때마다 아래 코드를 시행한다.
    if name == "practice.py": # == 는 왼쪽 오른쪽이 같은지 확인 해준다. = 은 값을 할당해줄 때 사용한다.
        continue # continue 를 포함하는 if 조건을 만족하는 경우 이번 바퀴의 남은 코드를 시행하지 않고 건너뛴다.
    if os.path.isfile(name): # ()속의 존재를 파일인지 폴더인지 확인하고 파일일때만 아래코드로 넘어가게 한다. 폴더를 필터링
        if name.endswith(".jpg"):
            front, ext = os.path.splitext(name) 
            new_name = name #여기까지는 new_name이 name으로 할당되었다. 
            count = 1
            while os.path.exists("이미지/" + new_name): # 이미지 폴더에 같은 이름을 가진 파일이 없을때까지 루프를 돈다.
                new_name = front + "_" + str(count) + ext   # str()는 숫자를 문자로 바꾸어준다. 숫자는 글자에 붙이지 못해서 바꾸어서 붙여야 함.
                count = count + 1    #이 줄이 없어서 while 문이 거짓이 되지 않게 되면 무한루프를 돌고 컴퓨터에 이상이 생긴다. ctrl + c 로 강제로 멈춤.
            os.rename(name, "이미지/" + new_name) # for name in files: 줄에서 고정해 준 name
        elif name.endswith(".py"):
            os.rename(name, "파이썬/" + name) # 이렇게 처리하면 파일명이 같을 때 충돌 문제를 해결하지 못한다.


#os.path.isfile() : 도구상자에서 꺼내 쓰는 방식, .endswith() 는 대상한테 직접 시키는 방식.
#"." 의 의미가 이것 안의/이것한테 의 의미로 해석되기에 이렇게 된다. 