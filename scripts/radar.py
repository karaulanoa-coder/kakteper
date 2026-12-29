"""Watches official sources. New documents that touch ordinary people go to data/inbox.json."""
import json, re, sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import requests
from common import SITE, DATA, UA

PEOPLE = re.compile(r"пенси|вклад|банк|кредит|микрозай|ипотек|штраф|водител|автомоб|транспортн|дорог|парков|осаго|техосмотр|налог|ндфл|вычет|маткапитал|материнск|пособи|выплат|льгот|мрот|прожиточн|зарплат|увольнен|трудов|отпуск|самозанят|жкх|коммунал|тариф|электроэнерг|жиль|квартир|долев|паспорт|загран|миграц|регистрац|пошлин|госуслуг|медицин|лекарств|полис|больничн|школ|вуз|студент|егэ|детск|дет(?:и|ям|ей)|семь|алимент|наследств|маркетплейс|потребител|сотов|связи|интернет|персональн\w+ данн|мошенн|сбереж|банкрот|майнинг|сим-карт|туризм|авиа|железнодорож|почт", re.I)
SKIP = re.compile(r"вооруж|военн|воинск|гвардейск|оборон|СВО|мобилиз|призыв|ратифиц|награж|назнач|присво|премия Президента|соболезн|телефонн\w+ разговор|встреч|заседани|совещани|посетил|принял\w* участие|ознакомил|инсайдерск|ценных бумаг|участников финансового рынка|RUONIA|субсиди\w+ регион|бюджетн\w+ кодекс", re.I)

def items(xml):
    A, root, out = "{http://www.w3.org/2005/Atom}", ET.fromstring(xml), []
    for i in list(root.iter("item")) + list(root.iter(A + "entry")):
        atom = i.tag.startswith(A)
        title = " ".join((i.findtext(A + "title" if atom else "title") or "").split())
        link = i.find(A + "link").get("href") if atom and i.find(A + "link") is not None else i.findtext("link")
        if title and link: out.append({"title": title, "url": link.strip()})
    return out

def fresh(found, seen, first_run):
    """New and relevant items. The first run only remembers what is already there."""
    new = [i for i in found if i["url"] not in seen]
    return [] if first_run else [i for i in new if PEOPLE.search(i["title"]) and not SKIP.search(i["title"])]

def main():
    DATA.mkdir(exist_ok=True)
    seen_file, inbox_file = DATA / "seen.json", DATA / "inbox.json"
    seen = json.loads(seen_file.read_text()) if seen_file.exists() else {}
    inbox = json.loads(inbox_file.read_text()) if inbox_file.exists() else []
    now, ok = datetime.now(timezone.utc).isoformat(timespec="seconds"), 0
    for name, url in SITE["feeds"].items():
        try:
            r = requests.get(url, headers=UA, timeout=30); r.raise_for_status(); found = items(r.content); ok += 1
        except Exception as e: print("не ответил:", name, e, file=sys.stderr); continue
        known = seen.get(name, [])
        hits = fresh(found, set(known), not known)
        for i in hits: inbox.append(i | {"source": name, "found": now}); print("новое:", name, "|", i["title"])
        seen[name] = list(dict.fromkeys([i["url"] for i in found] + known))[:400]
        print(f"{name}: {len(found)} записей, новых по теме {len(hits)}")
    if not ok: sys.exit("Ни один источник не ответил")
    seen_file.write_text(json.dumps(seen, ensure_ascii=False, indent=0)); inbox_file.write_text(json.dumps(inbox[-60:], ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
