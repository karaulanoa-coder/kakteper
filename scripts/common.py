import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "site.json").read_text())
DRAFTS, POSTS, DATA = ROOT / "content/drafts", ROOT / "content/posts", ROOT / "data"
UA = {"User-Agent": "Mozilla/5.0 (compatible; KakTeperBot/1.0; +https://kakteper.ru)"}
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
TR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", "a b v g d e e zh z i y k l m n o p r s t u f h c ch sh sch _ y _ e yu ya".split()))

def ru_date(iso, year=True):
    y, m, d = map(int, iso[:10].split("-"))
    return f"{d}\u00a0{MONTHS[m - 1]}" + (f"\u00a0{y}" if year else "")

def slugify(s):
    s = "".join(TR.get(c, c) for c in s.lower()).replace("_", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")

def load(folder):
    return [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]

def save(folder, post):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{post['slug']}.json").write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n")
