import html, json, re, shutil
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from itertools import groupby
import markdown
from jinja2 import Environment, FileSystemLoader
from common import ROOT, SITE, POSTS, MONTHS, load, ru_date
OUT, URL = ROOT / "dist", SITE["url"].rstrip("/")
BASE = "/" + URL.split("/", 3)[3] if URL.count("/") > 2 else ""
env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
env.filters["ru"] = ru_date

def nb(s):  # неразрывные пробелы: числа с единицами и короткие предлоги
    s = re.sub(r"(\d) (?=\d{3}\b|₽|%|руб|тыс|млн|лет|год|" + "|".join(MONTHS) + ")", "\\1\u00a0", s)
    return re.sub(r"(?<![\w-])([а-яА-Я]{1,2}) (?=\S)", "\\1\u00a0", s)
env.filters["nb"] = nb

def md(s):
    s = re.sub(r"\]\((?!https?://|/)[^)]*\)", "](/)", s.replace("<", "&lt;"))
    return markdown.markdown(nb(s))

def put(path, text):
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True)
    if BASE and path.endswith(".html"): text = re.sub(r'(href|src)="/(?!/)', rf'\1="{BASE}/', text)
    p.write_text(text)

def main(today=None):
    today = today or (datetime.now(timezone.utc) + timedelta(hours=3)).date()
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree(ROOT / "static", OUT / "static")
    posts = sorted(load(POSTS), key=lambda p: p["published"], reverse=True)
    for p in posts:
        p["path"], p["html"], p["sec"] = f"/{p['section']}/{p['slug']}/", md(p["body"]), SITE["sections"][p["section"]]
        p["live"] = p["effective"] <= today.isoformat()
    def days(ps): return [dict(iso=k, day=int(k[8:]), month=MONTHS[int(k[5:7]) - 1], year=k[:4], live=k <= today.isoformat(), posts=list(g)) for k, g in groupby(sorted(ps, key=lambda p: p["effective"]), key=lambda p: p["effective"])]
    soon = days([p for p in posts if not p["live"]]); past = days([p for p in posts if p["live"]])[::-1]
    menu = {k: v for k, v in SITE["sections"].items() if any(p["section"] == k for p in posts)}
    ctx = dict(site=SITE, url=URL, menu=menu, year=today.year)
    page = lambda t, path, **k: put(path.lstrip("/") + "index.html", env.get_template(t).render(path=path, **ctx, **k))
    page("home.html", "/", soon=soon, past=past, latest=posts[:8])
    for k, v in menu.items(): page("section.html", f"/{k}/", name=v, posts=[p for p in posts if p["section"] == k])
    for p in posts:
        ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": p["title"], "description": p["description"], "datePublished": p["published"], "dateModified": p["updated"], "inLanguage": "ru",
              "author": {"@type": "Organization", "name": SITE["name"], "url": URL + "/o-sayte/"}, "publisher": {"@type": "Organization", "name": SITE["name"]}, "mainEntityOfPage": URL + p["path"]}
        same = [x for x in posts if x is not p]; same.sort(key=lambda x: x["section"] != p["section"])
        page("post.html", p["path"], p=p, ld=json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c"), more=same[:3])
    page("about.html", "/o-sayte/")
    x = html.escape
    urls = [("/", None), ("/o-sayte/", None)] + [(f"/{k}/", None) for k in menu] + [(p["path"], p["updated"]) for p in posts]
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{x(URL + u)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in urls) + "</urlset>")
    put("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{x(SITE["name"])}</title><link>{URL}/</link><description>{x(SITE["tagline"])}</description><language>ru</language>' + "".join(
        f"<item><title>{x(p['title'])}</title><link>{x(URL + p['path'])}</link><guid>{x(URL + p['path'])}</guid><pubDate>{format_datetime(datetime.fromisoformat(p['published']))}</pubDate><description>{x(p['description'])}</description></item>" for p in posts[:30]) + "</channel></rss>")
    put("robots.txt", "User-agent: *\nDisallow: /\n" if SITE["demo"] else f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n")
    print("страниц со статьями:", len(posts))
if __name__ == "__main__": main()
