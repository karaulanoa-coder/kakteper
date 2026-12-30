(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.addEventListener("touchstart", () => {}, { passive: true }); // включает :active на iPhone

  // Волна от места нажатия на каждой кнопке
  document.addEventListener("pointerdown", e => {
    const k = e.target.closest(".key"); if (!k || k.disabled || calm) return;
    const r = k.getBoundingClientRect(), w = document.createElement("span"), d = Math.max(r.width, r.height) * 2.2;
    w.className = "wave"; w.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
    k.append(w); w.addEventListener("animationend", () => w.remove()); if (navigator.vibrate) navigator.vibrate(8);
  });

  // Отрывной календарь
  const data = $("#slides"), leaf = $("#leaf");
  if (data && leaf) {
    const S = JSON.parse(data.textContent), hero = $(".hero"), pad = $("#pad"), tear = $("#tear"), back = $("#back"), say = $("#say"); let i = 0;
    const days = iso => { const [y, m, d] = iso.split("-").map(Number), n = new Date(); return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(n.getFullYear(), n.getMonth(), n.getDate())) / 864e5); };
    const when = iso => { const n = days(iso); if (n < 1) return "Уже действует"; if (n === 1) return "Завтра"; const a = n % 10, b = n % 100; return `Через ${n}\u00a0${a === 1 && b !== 11 ? "день" : a > 1 && a < 5 && (b < 12 || b > 14) ? "дня" : "дней"}`; };
    const fill = () => {
      const s = S[i]; hero.style.setProperty("--c", s.color);
      $(".mo", leaf).textContent = s.month; $(".dd", leaf).textContent = s.day; $(".yr", leaf).textContent = s.year;
      $(".when", say).textContent = when(s.iso); const a = $("h2 a", say); a.textContent = s.title; a.href = $("#read").href = s.path;
      $("s", say).textContent = s.was; $("strong", say).textContent = s.now;
      back.disabled = i === 0; tear.firstChild.textContent = i === S.length - 1 ? "С начала" : "Оторвать листок";
      if (!calm) { say.classList.remove("in"); void say.offsetWidth; say.classList.add("in"); }
    };
    const go = n => {
      if (n < 0 || n === i) return;
      const fwd = n > i, last = n >= S.length, old = leaf.cloneNode(true); old.removeAttribute("id"); old.setAttribute("aria-hidden", "true");
      old.style.setProperty("--c", S[i].color); i = last ? 0 : n;
      if (calm) return fill();
      if (fwd) { old.classList.add("torn"); old.style.setProperty("--dx", (Math.random() * 30 + 25) * (Math.random() < .5 ? -1 : 1) + "vw"); pad.append(old); old.addEventListener("animationend", () => old.remove()); fill(); }
      else { fill(); leaf.classList.remove("put"); void leaf.offsetWidth; leaf.classList.add("put"); }
    };
    tear.hidden = back.hidden = S.length < 2; tear.onclick = () => go(i + 1); back.onclick = () => go(i - 1);
    if (S.length > 1) {
      leaf.classList.add("can"); let x0 = null, y0, t0;
      leaf.addEventListener("pointerdown", e => { x0 = e.clientX; y0 = e.clientY; t0 = Date.now(); leaf.classList.add("held"); });
      addEventListener("pointerup", e => { if (x0 === null) return; const dx = e.clientX - x0, dy = e.clientY - y0; x0 = null; leaf.classList.remove("held");
        if (dx > 50 && Math.abs(dx) > Math.abs(dy)) go(i - 1); else if (dx < -50 && Math.abs(dx) > Math.abs(dy)) go(i + 1); else if (Math.abs(dx) + Math.abs(dy) < 10 && Date.now() - t0 < 500) go(i + 1); });
      addEventListener("pointercancel", () => { x0 = null; leaf.classList.remove("held"); });
    }
    $(".when", say).textContent = when(S[0].iso);
  }

  // Фильтр по темам
  const box = $(".filters");
  if (box) { box.hidden = false; box.addEventListener("click", e => {
    const b = e.target.closest("[data-f]"); if (!b) return;
    const set = () => { $$("[data-f]", box).forEach(x => x.setAttribute("aria-pressed", x === b)); $$(".list .row").forEach(r => { r.hidden = b.dataset.f && r.dataset.sec !== b.dataset.f; }); };
    if (document.startViewTransition && !calm) { $$(".list .row").forEach((r, n) => r.style.viewTransitionName = "r" + n); document.startViewTransition(set); } else set();
  }); }

  // Шаги «Что делать» можно отмечать, отметки остаются в этом браузере
  const steps = $$(".body ol > li");
  if (steps.length) {
    const key = "steps:" + location.pathname; let done = []; try { done = JSON.parse(localStorage.getItem(key)) || []; } catch (e) {}
    steps.forEach((li, n) => {
      const b = document.createElement("button"); b.type = "button"; b.className = "step"; b.setAttribute("aria-pressed", done.includes(n));
      const t = document.createElement("span"); t.append(...li.childNodes); b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.500l4.500 4.500L19 7.500"/></svg>';
      if ($("a", t)) return li.append(...t.childNodes);
      b.append(t); li.append(b); li.parentNode.classList.add("steps");
      b.onclick = () => { const on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on); done = on ? [...done, n] : done.filter(x => x !== n); try { localStorage.setItem(key, JSON.stringify(done)); } catch (e) {} if (navigator.vibrate) navigator.vibrate(8); };
    });
  }

  const share = $("#share");
  if (share && (navigator.share || navigator.clipboard)) { share.hidden = false; share.onclick = async () => {
    try { if (navigator.share) return await navigator.share({ title: document.title, url: location.href });
      await navigator.clipboard.writeText(location.href); share.firstChild.textContent = "Ссылка скопирована"; share.classList.add("ok"); setTimeout(() => { share.firstChild.textContent = "Отправить близким"; share.classList.remove("ok"); }, 2200); } catch (e) {}
  }; }
})();
