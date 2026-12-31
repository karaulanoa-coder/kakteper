"""Gemini делает обложки к статьям и черновикам, у которых есть photo (описание кадра), но ещё нет картинки."""
import base64, io, json, os, sys, time
import requests
from PIL import Image
from common import ROOT, DRAFTS, POSTS, load, save
API = "https://generativelanguage.googleapis.com/v1beta/"
STYLE = """Photorealistic editorial photograph, looks like a real photo taken by a professional news photographer in present-day Russia.
Scene: {scene}
Natural light, true colours, real textures, slight depth of field, 35mm lens, wide 16:9 frame, main subject near the centre.
Strictly avoid: any readable text, letters, numbers, logos, brand marks, state emblems, flags, watermarks, real or famous people, faces looking at the camera, distorted hands, illustration or 3D render look, exaggerated blur."""

def models(key):
    r = requests.get(API + "models?pageSize=200", headers={"x-goog-api-key": key}, timeout=30); r.raise_for_status()
    names = [m["name"].split("/")[1] for m in r.json()["models"] if "image" in m["name"] and "generateContent" in m.get("supportedGenerationMethods", [])]
    return sorted(names, key=lambda n: ("flash" not in n, "preview" in n, n))

def generate(scene, key):
    last = "нет моделей для картинок"
    for m in models(key):
        r = requests.post(f"{API}models/{m}:generateContent", headers={"x-goog-api-key": key}, timeout=180,
            json={"contents": [{"parts": [{"text": STYLE.format(scene=scene)}]}], "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9"}}})
        if r.ok:
            for p in r.json().get("candidates", [{}])[0].get("content", {}).get("parts", []):
                if "inlineData" in p: print("модель:", m); return base64.b64decode(p["inlineData"]["data"])
            last = f"{m}: ответ без картинки"
        else: last = f"{m} {r.status_code}: {' '.join(r.text.split())[:260]}"
        print(last, file=sys.stderr)
        if r.status_code == 429: break
    raise RuntimeError(last)

def store(slug, raw):
    im = Image.open(io.BytesIO(raw)).convert("RGB"); w, h = im.size; nh = min(h, w * 9 // 16); nw = min(w, nh * 16 // 9)
    im = im.crop(((w - nw) // 2, (h - nh) // 2, (w + nw) // 2, (h + nh) // 2)); out = ROOT / "static" / "img"; out.mkdir(exist_ok=True)
    im.resize((1280, 720), Image.LANCZOS).save(out / f"{slug}.jpg", quality=82, optimize=True, progressive=True)
    im.resize((1280, 720), Image.LANCZOS).save(out / f"{slug}.webp", quality=78, method=6)
    im.resize((480, 270), Image.LANCZOS).save(out / f"{slug}-s.webp", quality=76, method=6)

def main():
    key, bad = os.environ.get("GEMINI_API_KEY"), 0
    if not key: return print("нет ключа Gemini")
    for folder in (POSTS, DRAFTS):
        for p in load(folder):
            if not p.get("photo") or p.get("image") or p.get("photo_tries", 0) >= 3: continue
            try: store(p["slug"], generate(p["photo"], key)); p["image"] = p["slug"]; print("фото:", p["slug"])
            except Exception as e:
                if " 429: " in str(e): return print("лимит Gemini на картинки исчерпан или не подключён")
                bad += 1; p["photo_tries"] = p.get("photo_tries", 0) + 1; print("не вышло:", p["slug"], e, file=sys.stderr)
            save(folder, p); time.sleep(4)
            if bad >= 2: return
if __name__ == "__main__": main()
