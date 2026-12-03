"""V3.0.5 public photo publisher. No personal material is accessed.
Offline migration preserves legacy previews without pretending they are originals.
Network discovery is opt-in; every candidate remains pending visual review.
"""
import argparse
import base64
import hashlib
import io
import json
import time
from pathlib import Path
from urllib.parse import quote, urlparse, urlencode, unquote

from PIL import Image, ImageOps
from discover_public_photos import QUERIES, LICENSES, API, RateLimited, fetch, search, seed_search, plain
from build_photo_pack import ROOT

DEST = ROOT / "assets/photos/v3"
LEGACY = ROOT / "assets/photos/approved-candidates.json"
FORMAT = "growthgarden-photo-catalog-v3"
# Current release scope: freeze acquisition at 500 candidates until explicitly revised.
RELEASE_TARGET = 500

def digest(data):
    return hashlib.sha256(data).hexdigest()

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)

def write_json(path, obj):
    write(path, json.dumps(obj, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode("utf-8"))

def image_bytes(raw, maximum):
    with Image.open(io.BytesIO(raw)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        if min(im.size) < 80:
            raise ValueError("image too small")
        im.thumbnail((maximum, maximum), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=82 if maximum > 320 else 78, method=4)
        return buf.getvalue(), list(im.size)

def asset(dest, raw, kind, maximum):
    data, size = image_bytes(raw, maximum)
    sha = digest(data)
    path = f"{kind}/{sha}.webp"
    if not (dest / path).exists():
        write(dest / path, data)
    return {"path":path, "sha256":sha, "bytes":len(data),
            "width":size[0], "height":size[1]}

def legacy_fingerprint(data):
    # Same FNV-1a signature as V3.0.4, to preserve existing review decisions.
    h = 2166136261
    for ch in data:
        h = ((h ^ ord(ch)) * 16777619) & 0xffffffff
    return f"{h:x}-{len(data)}"

def make_row(dest, row, raw, original=None):
    if row.get("license") not in LICENSES or row.get("license_url") != LICENSES[row["license"]]:
        raise ValueError("unsupported license")
    if not row.get("author") or not row.get("source","").startswith("https://commons.wikimedia.org/wiki/File:"):
        raise ValueError("missing attribution")
    word = row["word"]
    if not word.isascii() or not word.isalnum():
        raise ValueError("invalid word")
    r = {k:row[k] for k in ("word","file","author","license","license_url","source")}
    r.update(id=digest((word+"\n"+row["source"].replace(" ","_")).encode()),
             review="pending_visual", thumbnail=asset(dest, raw, "thumb", 320),
             original=asset(dest, original, "full", 1920) if original else None,
             changes="EXIF orientation; resized and WebP encoded",
             original_kind="normalized_full" if original else "legacy_preview_only")
    if "data" in row:
        r["legacy_fingerprint"] = legacy_fingerprint(row["data"])
        r["legacy_source"] = row["source"]
    return r

def read_catalog(dest):
    root = dest / "catalog.json"
    if not root.exists():
        return []
    cat = json.loads(root.read_text(encoding="utf-8"))
    if cat["format"] != FORMAT:
        raise ValueError("unknown catalog")
    rows = []
    for pack in cat["packs"]:
        p = dest / pack["path"]
        data = p.read_bytes()
        if digest(data) != pack["sha256"]:
            raise ValueError("existing pack checksum mismatch")
        shard = json.loads(data)
        if shard.get("format") != "growthgarden-photo-shard-v3" or shard.get("word") != pack["word"] or len(shard["photos"]) != pack["count"]:
            raise ValueError("existing pack metadata mismatch")
        for r in shard["photos"]:
            for field, kind in (("thumbnail","thumb"),("original","full")):
                a = r[field]
                if a is None and field == "original":
                    continue
                if a["path"] != f'{kind}/{a["sha256"]}.webp':
                    raise ValueError("invalid asset path")
                binary = (dest / a["path"]).read_bytes()
                if len(binary) != a["bytes"] or digest(binary) != a["sha256"]:
                    raise ValueError("existing image checksum mismatch")
        rows.extend(shard["photos"])
    if len(rows) != cat["count"]:
        raise ValueError("catalog count mismatch")
    return rows

def publish(dest, rows, failures):
    groups = {}
    for r in rows:
        groups.setdefault(r["word"], []).append(r)
    packs = []
    for word, items in sorted(groups.items()):
        for start in range(0, len(items), 20):
            obj = {"format":"growthgarden-photo-shard-v3",
                   "word":word,"photos":sorted(items[start:start+20], key=lambda r:r["id"])}
            data = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                              separators=(",",":")).encode()
            sha = digest(data)
            path = f"packs/{word}-{sha}.json"
            write(dest / path, data)
            packs.append({"word":word,"path":path,"count":len(obj["photos"]),
                          "sha256":sha,"bytes":len(data)})
    write_json(dest / "catalog.json", {"format":FORMAT,"count":len(rows),"packs":packs})
    write_json(dest / "build-report.json", {"count":len(rows),
        "full_count":sum(r["original"] is not None for r in rows),
        "legacy_preview_count":sum(r["original"] is None for r in rows),
        "words":len(groups), "word_counts":{word:len(items) for word,items in sorted(groups.items())},
        "failures":failures,"review":"pending_visual"})

def canonical_source(source):
    return unquote(source).replace(" ","_")

def backfill_originals(dest, rows, failures):
    """Only enrich already published candidates; preserve thumbnail and review identity."""
    for r in rows:
        if r["original"] is not None:
            continue
        try:
            name = r["file"].replace(" ","_")
            params = {"action":"query","format":"json","titles":"File:"+name,
                      "prop":"imageinfo","iiprop":"url|mime|extmetadata",
                      "iiextmetadatafilter":"Artist|LicenseShortName|LicenseUrl"}
            result = json.loads(fetch(API+"?"+urlencode(params),2_000_000))
            pages = list(result.get("query",{}).get("pages",{}).values())
            if len(pages)!=1 or not pages[0].get("imageinfo"):
                raise ValueError("original file not found")
            page = pages[0]
            info = page["imageinfo"][0]
            meta = info.get("extmetadata",{})
            lic = meta.get("LicenseShortName",{}).get("value")
            author = plain(meta.get("Artist",{}).get("value",""))
            url = info.get("url","")
            if canonical_source("https://commons.wikimedia.org/wiki/"+quote(page["title"])) != canonical_source(r["source"]):
                raise ValueError("source title mismatch")
            if lic != r["license"] or not author or not url.startswith("https://") or urlparse(url).hostname!="upload.wikimedia.org" or info.get("mime") not in ("image/jpeg","image/png","image/webp"):
                raise ValueError("source license or image metadata mismatch")
            original = asset(dest,fetch(url),"full",1920)
            if max(original["width"],original["height"]) <= 320:
                raise ValueError("source lacks higher-resolution image")
            r["original"] = original
            r["original_kind"] = "normalized_full"
            r["original_source_author"] = author
            publish(dest,rows,failures)
            print("FULL",r["word"],name,flush=True)
        except Exception as exc:
            failures.append({"word":r["word"],"file":r["file"],"stage":"backfill","error":str(exc)})
        time.sleep(.5)

def collect(dest, legacy, target, per_word, online, backfill=False, max_new=120, budget_seconds=900):
    rows = read_catalog(dest)
    existing = {(r["word"],canonical_source(r["source"])):r for r in rows}
    seen = set(existing)
    sources = {canonical_source(r["source"]) for r in rows}
    hashes = {r["thumbnail"]["sha256"] for r in rows}
    failures = []
    if legacy.exists():
        for r in json.loads(legacy.read_text(encoding="utf-8"))["photos"]:
            key = (r["word"],canonical_source(r["source"]))
            if key in existing:
                existing[key]["legacy_fingerprint"] = legacy_fingerprint(r["data"])
                existing[key]["legacy_source"] = r["source"]
                continue
            if key in seen or key[1] in sources:
                continue
            raw = base64.b64decode(r["data"].split(",",1)[1], validate=True)
            item = make_row(dest,r,raw)
            if item["thumbnail"]["sha256"] in hashes:
                continue
            rows.append(item); seen.add(key); sources.add(key[1]); hashes.add(item["thumbnail"]["sha256"])
    # Persist migrated catalog before network work; checkpoint after each word.
    publish(dest,rows,failures)
    if backfill:
        backfill_originals(dest,rows,failures)
        publish(dest,rows,failures)
    if not online:
        return rows
    deadline = time.monotonic() + budget_seconds
    start_count = len(rows)
    limit = min(target, RELEASE_TARGET, start_count + max_new)
    # Give uncovered words a chance before increasing variants of existing words.
    ordered = sorted(QUERIES.items(), key=lambda item: sum(r["word"]==item[0] for r in rows))
    for word,q in ordered:
        if len(rows) >= limit or time.monotonic() >= deadline:
            break
        count = sum(r["word"] == word for r in rows)
        if count >= per_word:
            continue
        try:
            candidates = seed_search(word) + search(q)
            for p in candidates:
                if count >= per_word or len(rows) >= limit or time.monotonic() >= deadline:
                    break
                name = p["title"].removeprefix("File:")
                source = "https://commons.wikimedia.org/wiki/File:" + quote(name.replace(" ","_"))
                key = (word,canonical_source(source))
                if key[1] in sources or key in seen or not p.get("imageinfo"):
                    continue
                info = p["imageinfo"][0]
                meta = info.get("extmetadata",{})
                lic = meta.get("LicenseShortName",{}).get("value")
                author = plain(meta.get("Artist",{}).get("value",""))
                url = info.get("url","")
                if info.get("size",0)>20_000_000:
                    url=info.get("thumburl","")
                if (lic not in LICENSES or not author or len(author)>300 or len(name)>500
                    or not url.startswith("https://") or urlparse(url).hostname!="upload.wikimedia.org"
                    or info.get("mime") != "image/jpeg" or not name.lower().endswith((".jpg",".jpeg"))):
                    continue
                try:
                    raw = fetch(url)
                    with Image.open(io.BytesIO(raw)) as im:
                        if min(im.size)<180 or max(im.size)<=320:
                            continue
                    item = make_row(dest,{"word":word,"file":name,"author":author,
                        "license":lic,"license_url":LICENSES[lic],"source":source},raw,raw)
                    if item["thumbnail"]["sha256"] in hashes:
                        continue
                    rows.append(item); seen.add(key); sources.add(key[1]); hashes.add(item["thumbnail"]["sha256"])
                    count += 1
                    print("OK",word,name,flush=True)
                except RateLimited:
                    raise
                except Exception as exc:
                    failures.append({"word":word,"file":name,"error":str(exc)})
                time.sleep(.5)
        except RateLimited as exc:
            failures.append({"word":word,"stage":"discovery","error":str(exc)})
            break
        except Exception as exc:
            failures.append({"word":word,"error":str(exc)})
        publish(dest,rows,failures)
        time.sleep(.5)
    publish(dest,rows,failures)
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--target",type=int,default=500)
    p.add_argument("--per-word",type=int,default=8)
    p.add_argument("--online",action="store_true")
    p.add_argument("--max-new",type=int,default=120)
    p.add_argument("--budget-seconds",type=int,default=900)
    p.add_argument("--backfill",action="store_true",help="Only restore missing high-resolution files for existing rows unless --online also specified")
    p.add_argument("--dest",type=Path,default=DEST)
    p.add_argument("--legacy",type=Path,default=LEGACY)
    a=p.parse_args()
    if not 1<=a.target<=10000 or not 1<=a.per_word<=20:
        p.error("target 1..10000; per-word 1..20")
    if not 1<=a.max_new<=300 or not 30<=a.budget_seconds<=3000:
        p.error("max-new 1..300; budget-seconds 30..3000")
    rows=collect(a.dest,a.legacy,a.target,a.per_word,a.online,a.backfill,a.max_new,a.budget_seconds)
    print(f"Published {len(rows)} candidates; parent review still required.")

if __name__=="__main__":
    main()
