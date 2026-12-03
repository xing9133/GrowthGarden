"""Audit actual bundled media; never equate candidates with reviewed assets."""
import base64, hashlib, io, json, wave
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def load(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))
def audit():
    seen=set(); results=[]; errors=[]
    for kind,path,key in [
        ("photo","assets/photos/approved-candidates.json","photos"),
        ("audio","assets/audio/environment-candidates.json","items")]:
        obj=load(path)
        for row in obj[key]:
            ident=row.get("id",row.get("file","unknown"))
            try:
                data=row["data"]
                raw=base64.b64decode(data.split(",",1)[-1],validate=True)
                digest=hashlib.sha256(raw).hexdigest()
                if digest in seen: raise ValueError("duplicate payload")
                if not row.get("source") or not row.get("license") or not row.get("license_url"):
                    raise ValueError("missing provenance")
                if kind=="photo":
                    with Image.open(io.BytesIO(raw)) as im:
                        im.verify()
                    with Image.open(io.BytesIO(raw)) as im:
                        im.load(); meta={"width":im.width,"height":im.height,"format":im.format}
                    if min(meta["width"],meta["height"])<80: raise ValueError("small image")
                else:
                    with wave.open(io.BytesIO(raw)) as w:
                        frames=w.readframes(w.getnframes())
                        meta={"seconds":w.getnframes()/w.getframerate(),"rate":w.getframerate(),"channels":w.getnchannels()}
                        if not frames or not any(frames): raise ValueError("empty or silent WAV")
                        if not 0.1<=meta["seconds"]<=10: raise ValueError("duration outside range")
                seen.add(digest)
                results.append({"kind":kind,"id":ident,"sha256":digest,"bytes":len(raw),"metadata":meta,"status":"decoded_pending_human_review"})
            except Exception as e:
                errors.append({"kind":kind,"id":ident,"error":str(e)})
    report={"decoded_photo_candidates":sum(r["kind"]=="photo" for r in results),"decoded_audio_candidates":sum(r["kind"]=="audio" for r in results),"human_review_verified_by_this_script":0,"items":results,"errors":errors}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return bool(errors)
if __name__=="__main__":
    raise SystemExit(audit())
