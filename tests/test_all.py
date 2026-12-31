import sys, pathlib
from datetime import date
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import radar, gate, write, build
from common import slugify

def test_radar_keeps_people_topics():
    f = [{"title": t, "url": str(i)} for i, t in enumerate(["Усилена ответственность за неоплату проезда по платным дорогам", "Полку присвоено наименование «гвардейский»", "Уточняется порядок жилищного обеспечения военнослужащих", "Подписан закон о страховых пенсиях"])]
    assert [i["url"] for i in radar.fresh(f, set(), False)] == ["0", "3"]
    assert radar.fresh(f, set(), True) == [] and [i["url"] for i in radar.fresh(f, {"0"}, False)] == ["3"]

def test_radar_reads_rss_and_atom():
    assert radar.items("<rss><channel><item><title>А\n Б</title><link>http://x/1</link></item></channel></rss>") == [{"title": "А Б", "url": "http://x/1"}]
    assert radar.items('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>В</title><link href="http://x/2"/></entry></feed>')[0]["url"] == "http://x/2"

SRC = "Штраф за неоплату проезда вырастет с 1 500 до 10 000 рублей. Закон вступит в силу 8 января 2027 года. Один штраф за сутки на каждую дорогу. " * 5
def good(): return {"title": "Штраф за неоплату платной дороги вырастет", "description": "С 8 января 2027 года за неоплату проезда легковой машине грозит 10 000 рублей вместо прежних 1 500 рублей, а не предупреждение.", "section": "avto", "effective": "2027-01-08",
    "who": ["Водители"], "table": [["Легковая", "1 500 ₽", "10 000 ₽"]], "body": "Новый штраф 10 000 рублей.\n\n## Что делать\n\n" + "Проверьте долг на сайте оператора дороги и оплатите вовремя сами. " * 20,
    "facts": [{"claim": "a", "url": "u", "quote": "с 1 500 до 10 000 рублей"}, {"claim": "b", "url": "u", "quote": "в силу 8 января 2027"}, {"claim": "c", "url": "u", "quote": "Один штраф за сутки"}]}

def test_gate():
    assert gate.check(good(), {"u": SRC}) == []
    p = good(); p["body"] += " Скидка 77%."; p["facts"][0]["quote"] = "министр обещал всё отменить"
    b = " ".join(gate.check(p, {"u": SRC})); assert "77" in b and "нет в источнике" in b

def test_writer():
    item = {"title": "т", "url": "u", "source": "Кремль"}
    d, _ = write.draft(item, fetch=lambda u: SRC, model=lambda p: good()); assert d["problems"] == [] and d["slug"].startswith("shtraf")
    calls = []; d, _ = write.draft(item, fetch=lambda u: SRC, model=lambda p: calls.append(1) or good() | {"effective": "", "missing": ["размер штрафа"]})
    assert len(calls) == 1 and d["problems"] == ["нет даты вступления в силу", "найти: размер штрафа"]
    assert write.draft(item, fetch=lambda u: SRC, model=lambda p: {"skip": True, "reason": "не для людей"}) == (None, "не для людей")

def test_site_builds():
    build.main(date(2026, 12, 30)); home = (build.OUT / "index.html").read_text()
    import json as j
    slides = j.loads(home.split('id="slides">')[1].split("</script>")[0])
    assert [x["iso"] for x in slides] == sorted(x["iso"] for x in slides) and slides[0]["when"] == "Через 2\u00a0дня"
    import re
    for f in build.OUT.rglob("*.html"):
        for h in re.findall(r'href="' + build.BASE + r'(/[^"#]*)"', f.read_text()):
            t = build.OUT / h.split("?")[0].lstrip("/"); assert (t / "index.html").exists() or t.is_file(), (f, h)
    build.main(date(2027, 1, 2)); assert "действует с 1" in (build.OUT / "index.html").read_text()

def test_markdown_safe():
    o = build.md("<script>x</script> [a](javascript:alert(1))"); assert "<script" not in o and "javascript" not in o

def test_when():
    d = date(2026, 12, 30); assert [build.when(x, d) for x in ("2026-12-30", "2026-12-31", "2027-01-20", "2027-01-10")] == ["Уже действует", "Завтра", "Через 21\u00a0день", "Через 11\u00a0дней"]

def test_plan_draft():
    item = {"plan": "x", "title": "т", "source": "план", "query": "штраф", "must": "сколько", "photo": "road", "urls": ["u", "bad"]}
    def fetch(u):
        if u == "bad": raise OSError
        return SRC
    seen = []; d, _ = write.draft(item, fetch=fetch, model=lambda p: seen.append(p) or good())
    assert d["plan"] == "x" and d["photo"] == "road" and [s["url"] for s in d["sources"]] == ["u"] and "«штраф»" in seen[0]

def test_plan_is_valid():
    plan, due = write.planned("2026-12-30"); assert due == [] and len({i["plan"] for i in plan}) == len(plan) >= 5
    for i in plan: date.fromisoformat(i["from"]); assert i["urls"] and i["must"] and i["photo"] and write.PLAN.format(**i)

def test_photo_files(tmp_path, monkeypatch):
    import images, io; from PIL import Image
    monkeypatch.setattr(images, "ROOT", tmp_path); (tmp_path / "static").mkdir(); b = io.BytesIO(); Image.new("RGB", (1000, 800)).save(b, "PNG"); images.store("a", b.getvalue())
    assert Image.open(tmp_path / "static/img/a.jpg").size == (1200, 675) and Image.open(tmp_path / "static/img/a-s.webp").size == (480, 270)

def test_busy_gemini_keeps_queue(tmp_path, monkeypatch):
    import json as j
    q = [{"title": str(n), "url": f"u{n}", "source": "s"} for n in range(6)]
    (tmp_path / "inbox.json").write_text(j.dumps(q)); monkeypatch.setattr(write, "DATA", tmp_path); monkeypatch.setattr(write, "DRAFTS", tmp_path / "drafts"); monkeypatch.setenv("GEMINI_API_KEY", "k")
    calls = []
    def busy(i): calls.append(i); raise write.Busy("429")
    monkeypatch.setattr(write, "draft", busy); write.main()
    assert len(calls) == 1 and j.loads((tmp_path / "inbox.json").read_text()) == q

def test_pdf_source(monkeypatch):
    import io; from pypdf import PdfWriter
    b = io.BytesIO(); w = PdfWriter(); w.add_blank_page(100, 100); w.write(b)
    class R:
        content = b.getvalue()
        def raise_for_status(self): pass
    monkeypatch.setattr(write.requests, "get", lambda *a, **k: R()); assert write.page_text("u") == ""

def test_ping_only_fresh():
    import ping; from datetime import datetime, timezone
    p = lambda s, d: {"section": "avto", "slug": s, "updated": d + "T00:00:00+00:00"}
    now = datetime(2026, 12, 31, tzinfo=timezone.utc); u = ping.fresh_urls([p("new", "2026-12-30"), p("old", "2026-12-01")], now)
    assert [x.split("/", 3)[3] for x in u] == ["", "avto/", "avto/new/"] and ping.fresh_urls([p("old", "2026-12-01")], now) == []
