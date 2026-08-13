import requests
from bs4 import BeautifulSoup
# requests는 통째로 불러오기(import), BeautifulSoup은 bs4에서 하나만 꺼내기(from~import).
# 여러 개 쓸 거면 통째로, 하나만 쓸 거면 선택해서 불러온다.

url = "https://books.toscrape.com/"
# 주소를 변수에 담으면 여러 번 쓰거나 수정할 때 편하다. (필수는 아님)

응답 = requests.get(url)
# url에 페이지를 요청. 응답이 담긴다. 연결 정상이면 status_code로 200을 준다. 여기서 응답에 url 페이지 정보가 다 담긴다. 

응답.encoding = "utf-8"
# 깨진 글자(Â£)를 고침. "이 페이지를 utf-8로 해석하라"고 지정.

수프 = BeautifulSoup(응답.text, "html.parser")
# 응답.text(분석 안 된 긴 글자 덩어리)를 넘겨서, 검색 가능한 구조로 바꿔줌.  아까 응답에 담긴 정보중 응답.text는 HTML 본문을 꺼내는 것이다.
# 구조가 있어야 find로 태그를 찾을 수 있다. "html.parser"는 HTML 방식으로 분석하라는 옵션.

책들 = 수프.find_all("article", class_="product_pod")
# find_all은 조건에 맞는 걸 전부 찾아 리스트로 준다. (find는 하나만)
# h3가 아니라 article로 찾은 이유: 제목(h3)과 가격(p)을 둘 다 품은 상자가 article이라서.
# class = HTML 태그에 붙은 분류 이름표(같은 태그를 용도별로 구별). "article 태그 중에서 class가 product_pod인 것을 전부 찾으라는 것"이야. "product_pod 태그"가 아니라 "product_pod라는 이름표가 붙은 article"인 거지.
# class_에 밑줄: 파이썬 예약어 class(클래스 정의)와 겹쳐서, 구별하려고 밑줄을 붙임.

for 책 in 책들:
    책이름 = 책.find("h3").find("a")["title"]
    # 체이닝: h3를 먼저 찾고 그 안에서 a를 찾음. 그냥 find("a")면 앞의 이미지 a를 집어서 title이 없어 KeyError.  
    # h3 에서는 p 나 article과 달리 다양한 class로 나뉘어 지지 않아서 따로 class_= 으로 정의해 주지 않아도 되는것임.
    # ["title"] = a 태그의 title 속성값(온전한 제목)을 꺼냄.
    가격 = 책.find("p", class_="price_color").text
    # .text = 태그 안의 글자만 꺼냄(<p>£51.77</p> → £51.77).
    # 제목은 속성값(["title"]), 가격은 태그 안 글자(.text) — 꺼내는 위치가 다름.
    print(책이름, "-", 가격)