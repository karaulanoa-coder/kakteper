"""approve.py SLUG — переносит проверенный черновик на сайт"""
import json, sys
from datetime import datetime, timezone
from common import DRAFTS, POSTS, save
if len(sys.argv) != 2: sys.exit(__doc__)
p = DRAFTS / f"{sys.argv[1]}.json"; post = json.loads(p.read_text())
if post.get("problems"): sys.exit("Сначала исправьте:\n- " + "\n- ".join(post["problems"]))
post["published"] = post["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
save(POSTS, post); p.unlink(); print("на сайт:", post["slug"])
