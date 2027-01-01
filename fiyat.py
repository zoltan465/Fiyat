import json, re, time, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from urllib.parse import urljoin

SITE = "https://www.mismarsanalmarket.com/"
SAYFALAR = ["", "sut-kahvaltilik", "et-tavuk-balik", "gida-sekerleme",
            "icecek", "deterjan-temizlik", "meyve-sebze", "kagit-kozmetik"]
FIYAT = re.compile(r"^\d{1,3}(\.\d{3})*,\d{2}")
KIMLIK = "kisisel-fiyat-takip/1.0"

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

durum = []
okuyucu = Okuyucu()

def indir(url):
    istek = urllib.request.Request(url, headers={"User-Agent": KIMLIK})
    return urllib.request.urlopen(istek, timeout=30).read().decode("utf-8", "replace")

try:
    robots = urllib.robotparser.RobotFileParser()
    try:
        robots.parse(indir(SITE + "robots.txt").splitlines())
    except urllib.error.HTTPError as hata:
        if hata.code != 404:
            raise
        robots.parse([])
    for sayfa in SAYFALAR:
        url = SITE + sayfa
        if not robots.can_fetch(KIMLIK, url):
            durum.append("izin yok: " + url)
            continue
        try:
            okuyucu.urun = None
            okuyucu.feed(indir(url))
            durum.append(url + " toplam: " + str(len(okuyucu.sonuc)))
        except Exception as hata:
            durum.append(url + " HATA: " + str(hata))
        time.sleep(3)
except Exception as hata:
    durum.append("robots.txt HATA: " + str(hata))

with open("veri.json", "w", encoding="utf-8") as f:
    json.dump({"durum": durum, "urunler": list(okuyucu.sonuc.values())},
              f, ensure_ascii=False, indent=1)
print("\n".join(durum))
