import requests
from bs4 import BeautifulSoup

url = "https://books.toscrape.com/"
응답 = requests.get(url)
수프 = BeautifulSoup(응답.text, "html.parser")

제목들 = 수프.find_all("h3")      # 모든 h3 태그를 리스트로

for 제목 in 제목들:
    a태그 = 제목.find("a")        # h3 덩어리 안에서 a 태그 찾기
    책이름 = a태그["title"]        # a 태그의 title 속성값 꺼내기
    print(책이름)