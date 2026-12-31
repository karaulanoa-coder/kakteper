"""После публикации сообщает Яндексу (протокол IndexNow) адреса страниц, которые менялись за последние два дня."""
from datetime import datetime, timedelta, timezone
import requests
from common import SITE, POSTS, load

def fresh_urls(posts, now):
    new = [p for p in posts if datetime.fromisoformat(p["updated"]) > now - timedelta(days=2)]
    paths = ["/"] + sorted({f"/{p['section']}/" for p in new}) + [f"/{p['section']}/{p['slug']}/" for p in new]
    return [SITE["url"].rstrip("/") + p for p in paths] if new else []

def main():
    urls, key, url = fresh_urls(load(POSTS), datetime.now(timezone.utc)), SITE.get("indexnow"), SITE["url"].rstrip("/")
    if SITE["demo"] or not key or not urls: return print("сообщать не о чем")
    r = requests.post("https://yandex.com/indexnow", timeout=30, json={"host": url.split("//")[1], "key": key, "keyLocation": f"{url}/{key}.txt", "urlList": urls})
    print("Яндекс ответил:", r.status_code, r.text[:300], "| адресов:", len(urls)); r.raise_for_status()

if __name__ == "__main__": main()
