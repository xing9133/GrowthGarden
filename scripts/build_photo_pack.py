"""Download only curated Commons photos and create a parent-review JSON pack.

No personal data is read or sent. No image enters scored training before review.
"""
import base64
import io
import json
import hashlib
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
UA = "GrowthGardenPhotoPack/1.0 (https://github.com/xing9133/GrowthGarden)"
MAX_DOWNLOAD = 20 * 1024 * 1024

def get_image(name):
    name = name.replace(" ", "_")
    md5 = hashlib.md5(name.encode("utf-8")).hexdigest()
    url = f"https://upload.wikimedia.org/wikipedia/commons/{md5[0]}/{md5[:2]}/{quote(name, safe='')}"
    request = Request(url, headers={"User-Agent": UA})
    with urlopen(request, timeout=35) as response:
        raw = response.read(MAX_DOWNLOAD + 1)
    if len(raw) > MAX_DOWNLOAD:
        raise ValueError("image exceeds download limit")
    with Image.open(io.BytesIO(raw)) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((320, 320), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        image.save(out, "JPEG", quality=74, optimize=True)
    result = "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("ascii")
    if len(result) >= 180000:
        raise ValueError("compressed image exceeds app limit")
    return result

def build():
    manifest = json.loads((ROOT / "assets/photo-manifest.json").read_text(encoding="utf-8"))
    photos, failures = [], []
    for row in manifest:
        try:
            photos.append({**row, "data": get_image(row["file"]), "changes": "EXIF orientation applied; resized and JPEG compressed"})
            print("OK:", row["file"])
        except Exception as exc:
            failures.append({"file": row["file"], "error": str(exc)})
            print("FAILED:", row["file"], exc)
        time.sleep(1)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    (out / "growthgarden-photo-pack.json").write_text(json.dumps({"format":"growthgarden-photo-pack-v1","photos":photos,"failures":failures},ensure_ascii=False), encoding="utf-8")
    (out / "photo-credits.json").write_text(json.dumps([{k:v for k,v in r.items() if k!="data"} for r in photos],ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Downloaded {len(photos)}/{len(manifest)} candidates; visual review still required.")
    if failures:
        raise SystemExit(1)

if __name__ == "__main__":
    build()
