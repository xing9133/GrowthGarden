"""Build short, low-peak, review-only clips from pinned CC0 recordings."""
import base64, hashlib, io, json, math, struct, wave
from pathlib import Path
from urllib.request import Request, urlopen
ROOT=Path(__file__).resolve().parents[1]
def clip(raw):
    with wave.open(io.BytesIO(raw)) as w:
        rate=w.getframerate()
        channels=w.getnchannels()
        if w.getsampwidth()!=2 or channels not in (1,2) or rate<16000:
            raise ValueError("unsupported PCM")
        w.setpos(min(rate,w.getnframes()//4))
        n=min(rate*3,w.getnframes()-w.tell())
        samples=struct.unpack("<"+"h"*(n*channels),w.readframes(n))
    mono=[sum(samples[i:i+channels])/channels for i in range(0,len(samples),channels)]
    # Simple box-average low-pass and downsample to 16 kHz.
    out=[]
    for i in range(int(len(mono)*16000/rate)):
        a=int(i*rate/16000); b=max(a+1,int((i+1)*rate/16000))
        out.append(sum(mono[a:b])/len(mono[a:b]))
    if not out: raise ValueError("empty audio")
    peak=max(abs(v) for v in out)
    if not peak: raise ValueError("silent audio")
    fade=800
    vals=[int(v*min(1,6000/peak)*min(1,i/fade,(len(out)-1-i)/fade)) for i,v in enumerate(out)]
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)
        w.writeframes(struct.pack("<"+"h"*len(vals),*vals))
    return base64.b64encode(buf.getvalue()).decode("ascii")
def main():
    rows=json.loads((ROOT/"assets/audio/environment-manifest.json").read_text())
    items=[]; failures=[]
    for r in rows:
        try:
            if not r["url"].startswith("https://github.com/DNAABR/ambient-sounds-library/releases/download/") or r["bytes"]>30_000_000: raise ValueError("unapproved source")
            with urlopen(Request(r["url"],headers={"User-Agent":"GrowthGarden/3.0"}),timeout=60) as f:
                raw=f.read(r["bytes"]+1)
            if len(raw)!=r["bytes"] or hashlib.sha256(raw).hexdigest()!=r["sha256"]: raise ValueError("source checksum mismatch")
            items.append({**r,"data":clip(raw),"changes":"3-second excerpt; mono 16kHz PCM; peak cap and fades; listening review required"})
            print("OK",r["id"])
        except Exception as e:
            failures.append({"id":r["id"],"error":str(e)});print("FAILED",r["id"],e)
    out=ROOT/"dist";out.mkdir(exist_ok=True)
    (out/"environment-candidates.json").write_text(json.dumps({"format":"growthgarden-environment-v1","items":items,"failures":failures},ensure_ascii=False))
    if failures: raise SystemExit(1)
if __name__=="__main__":main()
