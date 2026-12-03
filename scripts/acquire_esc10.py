"""Acquire ESC-10 field recordings only; preserve original attribution.
Additional examples are not additional unique sound categories."""
import csv, io, json, re, hashlib, time
from urllib.request import Request,urlopen
from pathlib import Path
from build_environment_pack import clip
ROOT=Path(__file__).resolve().parents[1]
BASE="https://raw.githubusercontent.com/karolpiczak/ESC-50/master/"
def get(path,limit=2000000):
    with urlopen(Request(BASE+path,headers={"User-Agent":"GrowthGarden/3.0.3"}),timeout=30) as f:
        data=f.read(limit+1)
    if len(data)>limit: raise ValueError("oversize")
    return data
def main():
    pack=json.loads((ROOT/"assets/audio/environment-candidates.json").read_text())
    existing=[r for r in pack["items"] if not r["id"].startswith("esc10-")]
    credits=get("LICENSE").decode()
    rows=list(csv.DictReader(io.StringIO(get("meta/esc50.csv").decode())))
    categories={"dog":5,"rooster":6,"rain":5,"sea_waves":6,"crackling_fire":4,"clock_tick":5,"helicopter":5,"chainsaw":5}
    selected=[]; failures=[]; shortages=[]; sources=set()
    for category,limit in categories.items():
        count=0
        for r in rows:
            if count>=limit: break
            if r["category"]!=category or r["esc10"].lower()!="true" or r["src_file"] in sources: continue
            stem=r["filename"].rsplit("-",1)[0]
            match=re.search(r"^- \["+re.escape(stem)+r"\.ogg\]: (.*?) \((https?://[^ )]+)\) by (.*?) \[(CC0|CC-BY)\]$",credits,re.M)
            if not match: continue
            title,source,creator,original_license=match.groups()
            try:
                raw=get("audio/"+r["filename"])
                selected.append({"id":"esc10-"+stem.lower(),"category":category,"title":title,"creator":creator,"source":source,"license":"CC BY 3.0","license_url":"https://creativecommons.org/licenses/by/3.0/","original_license":original_license,"dataset":"ESC-10; Karol J. Piczak (2015)","dataset_url":"https://github.com/karolpiczak/ESC-50","url":BASE+"audio/"+r["filename"],"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"data":clip(raw),"changes":"3-second mono excerpt, 16kHz, peak cap and fades","review":"pending_listening"})
                sources.add(r["src_file"]);count+=1
                print("OK",category,r["filename"],flush=True)
            except Exception as e: failures.append({"id":r["filename"],"error":str(e)})
            time.sleep(.2)
        if count<limit: shortages.append({"category":category,"missing":limit-count})
    out=ROOT/"dist";out.mkdir(exist_ok=True)
    (out/"environment-candidates.json").write_text(json.dumps({"format":"growthgarden-environment-v1","items":existing+selected,"failures":failures,"shortages":shortages},ensure_ascii=False))
    print("New recordings:",len(selected),"total candidates:",len(existing+selected))
    print("Recovered download errors:",json.dumps(failures),flush=True)
    print("Unfilled quotas:",json.dumps(shortages),flush=True)
    if shortages: raise SystemExit(1)
if __name__=="__main__":main()
