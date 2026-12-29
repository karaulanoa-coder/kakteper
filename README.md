# Как теперь
Сайт о том, что меняется в российских законах и правилах.

`radar.py` следит за официальными лентами → `write.py` (Gemini) пишет черновик → `gate.py` ловит числа и цитаты, которых нет в источнике → проверка по `REVIEW.md` → `approve.py` → `build.py` собирает сайт. Без проверки на сайт ничего не попадает.

Локально: `pip install -r requirements.txt && python -m pytest tests && python scripts/build.py`.
Секрет `GEMINI_API_KEY`: Settings → Secrets and variables → Actions.
Домен: DNS в Cloudflare в режиме «DNS only» (серое облако), записи A на GitHub Pages. Проксирование не включать: в России оно мешает загрузке. После подключения указать в `site.json` адрес `https://kakteper.ru`.
`demo: true` закрывает сайт от поисковиков.
