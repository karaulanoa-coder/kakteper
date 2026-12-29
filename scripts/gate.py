"""Проверки без ИИ. Пустой список — черновик можно отдавать на проверку."""
import re
from common import SITE
CLICHES = ["стоит отметить", "важно понимать", "в современном мире", "играет важную роль", "играет ключевую роль", "давайте разберёмся", "не секрет, что", "в рамках", "данный закон", "осуществля", "является", "на сегодняшний день", "таким образом", "подводя итог"]
norm = lambda s: re.sub(r"\W+", " ", s.lower().replace("ё", "е")).strip()
nums = lambda s: set(re.findall(r"\d+(?:,\d+)?", re.sub(r"(?<=\d)[\s\u00a0\u202f](?=\d{3}\b)", "", s)))

def check(p, texts):
    bad, body, all_text = [], p["body"], " ".join(texts.values())
    visible = " ".join([p["title"], p["description"], body] + [c for r in p["table"] for c in r])
    if p["section"] not in SITE["sections"]: bad.append("нет такого раздела")
    if not 30 <= len(p["title"]) <= 80: bad.append(f"заголовок {len(p['title'])} знаков, нужно 30–80")
    if not 90 <= len(p["description"]) <= 180: bad.append(f"описание {len(p['description'])} знаков, нужно 90–180")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", p.get("effective") or ""): bad.append("нет даты вступления в силу")
    if not p["table"] or any(len(r) != 3 for r in p["table"]): bad.append("нужна таблица: что, было, стало")
    if len(p.get("who", [])) < 1: bad.append("не сказано, кого касается")
    if len(body.split()) < 150: bad.append("текст короче 150 слов")
    if not re.search(r"^## \S", body, re.M): bad.append("нет подзаголовков")
    for f in p.get("facts", []):
        q = norm(f.get("quote", ""))
        if len(q.split()) < 3 or q not in norm(texts.get(f.get("url"), "")): bad.append("нет в источнике: " + f.get("claim", "")[:90])
    if len(p.get("facts", [])) < 3: bad.append("меньше трёх фактов с цитатами")
    known = nums(all_text)
    bad += [f"числа нет в источнике: {n}" for n in sorted(nums(re.sub(r"^\s*\d+\.\s", " ", visible, flags=re.M)) - known)]
    bad += [f"штамп: {c}" for c in CLICHES if c in body.lower()]
    return bad
