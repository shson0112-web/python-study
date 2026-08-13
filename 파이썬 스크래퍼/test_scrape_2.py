import requests, csv, time
from bs4 import BeautifulSoup

결과 = [] # 반복문 밖에 위치해 초기화 되지 않게 해야됨.

for 번호 in range(1, 51):
    url = f"https://books.toscrape.com/catalogue/page-{번호}.html" # f-string 으로 고정된 문자열에 {}로 변수삽입. {}안에는 식도 삽입 가능
    응답 = requests.get(url)
    if 응답.status_code != 200: # != 의 뜻은 부정이다. 200이 아니면 break하라.
        break
    응답.encoding = "utf-8"
    수프 = BeautifulSoup(응답.text, "html.parser")
    책들 = 수프.find_all("article", class_="product_pod")

    for 책 in 책들:
        책이름 = 책.find("h3").find("a")["title"]
        가격 = 책.find("p", class_="price_color").text
        결과.append({"제목": 책이름, "가격": 가격})   # append=리스트 끝에 항목 하나 추가. 키,값이 하나만 존재하는 딕셔너리를 리스트에 집어넣는다.결과 = [{"제목": "A", "가격": "£51.77"},{"제목": "B", "가격": "£53.74"}]처럼

    print(f"page {번호} 완료 (누적 {len(결과)})")
    #len([10, 20, 30])          # 3
    #len("hello")               # 5   문자 수
    #len({"a": 1, "b": 2})      # 2   키 개수  여기선 "결과" list 에 존재하는 dict 개수

    time.sleep(0.3)  # 0.3 초 정지

with open("books.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=["제목", "가격"])
    writer.writeheader()
    writer.writerows(결과)

    # 이 스크래퍼는 단순한 정적 페이지만 가능, 동적페이지 (무한 스크롤, 더보기 버튼등) 은 request로 HTML 원본 받아도 의미 없음 껍떼기임 JS로 봐야됨. 