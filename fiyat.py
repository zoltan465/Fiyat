import json, re, time, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from urllib.parse import urljoin

SITE = "https://www.mismarsanalmarket.com/"
SAYFALAR = ["", "sut-kahvaltilik", "et-tavuk-balik", "gida-sekerleme",
            "icecek", "deterjan-temizlik", "meyve-sebze", "kagit-kozmetik"]
FIYAT = re.compile(r"^\d{1,3}(\.\d{3})*,\d{2}")

class Okuyucu(HTMLParser):
    def __init__(self):
        super().__init__()
        self.link = None
        self.ad = ""
        self.urun = None
        self.sonuc = {}

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.link = urljoin(SITE, dict(attrs).get("href") or "")
            self.ad = ""

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            ad = " ".join(self.ad.split())
            if ad and self.link.startswith(SITE):
                self.urun = (ad, self.link)
            self.link = None

    def handle_data(self, data):
        if self.link:
            self.ad += data
            return
        m = FIYAT.match(data.strip())
        if m and self.urun:
            fiyat = float(m.group().replace(".", "").replace(",", "."))
            ad, link = self.urun
            eski = self.sonuc.get(link)
            if not eski or fiyat < eski["fiyat"]:
                self.sonuc[link] = {"ad": ad, "fiyat": fiyat,
                                    "market": "Mismar", "link": link}

robots = urllib.robotparser.RobotFileParser(SITE + "robots.txt")
robots.read()
okuyucu = Okuyucu()

for sayfa in SAYFALAR:
    url = SITE + sayfa
    if not robots.can_fetch("*", url):
        print("İzin yok:", url)
        continue
    try:
        istek = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(istek, timeout=30).read()
        okuyucu.urun = None
        okuyucu.feed(html.decode("utf-8", "replace"))
        print(url, "toplam ürün:", len(okuyucu.sonuc))
    except Exception as hata:
        print(url, "HATA:", hata)
    time.sleep(3)

if not okuyucu.sonuc:
    raise SystemExit("Hiç ürün bulunamadı")

with open("veri.json", "w", encoding="utf-8") as f:
    json.dump(list(okuyucu.sonuc.values()), f, ensure_ascii=False, indent=1)
