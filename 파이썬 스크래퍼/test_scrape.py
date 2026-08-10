import requests
from bs4 import BeautifulSoup

url = "https://books.toscrape.com/"
응답 = requests.get(url)
응답.encoding = "utf-8"                              # ← 추가된 줄
수프 = BeautifulSoup(응답.text, "html.parser")

책들 = 수프.find_all("article", class_="product_pod")

for 책 in 책들:
    책이름 = 책.find("h3").find("a")["title"]
    가격 = 책.find("p", class_="price_color").text
    print(책이름, "-", 가격)