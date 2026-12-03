"""Discover additional *candidate* natural recordings from Commons.
Human review must confirm real field recording, identity and sound suitability.
Never auto-enable a clip or treat a file-name match as verified content.
"""
import json, hashlib, subprocess, tempfile, time
from pathlib import Path
from urllib.parse import urlencode, quote, urlparse
from discover_public_photos import fetch, plain, ROOT, API
from build_environment_pack import clip
QUERIES={
"cow":"cow mooing recording","sheep":"sheep bleating sound","horse":"horse neigh recording","duck":"duck quacking sound","frog":"frog calling recording","bird":"bird song recording",
"door_knock":"door knocking sound","doorbell":"doorbell sound recording","vacuum":"vacuum cleaner sound","washer":"washing machine sound","water_tap":"running tap water sound",
"train":"train passing sound recording","bicycle_bell":"bicycle bell sound","car_horn":"car horn sound recording","thunder":"thunder sound recording","siren":"emergency vehicle siren recording"}
LICENSES={"CC0 1.0":"https://creativecommons.org/publicdomain/zero/1.0/","CC BY 3.0":"https://creativecommons.org/licenses/by/3.0/","CC BY 4.0":"https://creativecommons.org/licenses/by/4.0/","CC BY-SA 3.0":"https://creativecommons.org/licenses/by-sa/3.0/","CC BY-SA 4.0":"https://creativecommons.org/licenses/by-sa/4.0/"}
def search(q):
    params={"action":"query","format":"json","generator":"search","gsrsearch":q+" filetype:audio","gsrnamespace":6,"gsrlimit":16,"prop":"imageinfo","iiprop":"url|mime|extmetadata","iiextmetadatafilter":"Artist|LicenseShortName|LicenseUrl"}
    data=json.loads(fetch(API+"?"+urlencode(params),2_000_000))
    return sorted(data.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",999))
def main():
    old=json.loads((ROOT/"assets/audio/environment-candidates.json").read_text())
    items=list(old["items"]); sources={r["source"] for r in items}; hashes={r["sha256"] for r in items if "sha256" in r}; failures=[]
    for category,q in QUERIES.items():
        if any(r.get("category")==category for r in items): continue
        try:
            for page in search(q):
                name=page["title"].removeprefix("File:"); source="https://commons.wikimedia.org/wiki/File:"+quote(name.replace(" ","_"))
                if source in sources or not name.lower().endswith((".ogg",".oga",".wav",".flac",".mp3",".opus")): continue
                info=page["imageinfo"][0]; meta=info["extmetadata"]; lic=meta.get("LicenseShortName",{}).get("value"); author=plain(meta.get("Artist",{}).get("value","")); url=info.get("url","")
                if lic not in LICENSES or not author or len(author)>300 or urlparse(url).hostname!="upload.wikimedia.org" or not url.startswith("https://"): continue
                try:
                    raw=fetch(url); digest=hashlib.sha256(raw).hexdigest()
                    if digest in hashes: continue
                    with tempfile.TemporaryDirectory() as tmp:
                        src=Path(tmp)/"source"; dst=Path(tmp)/"out.wav";src.write_bytes(raw)
                        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(src),"-t","5","-ac","1","-ar","16000","-c:a","pcm_s16le",str(dst)],check=True,timeout=40)
                        data=clip(dst.read_bytes())
                    items.append({"id":"commons-"+str(page["pageid"]),"category":category,"title":name,"creator":author,"source":source,"license":lic,"license_url":LICENSES[lic],"url":url,"sha256":digest,"bytes":len(raw),"data":data,"changes":"Short mono 16kHz excerpt, peak cap and fades","review":"pending_listening","recording_origin":"unverified_search_candidate"})
                    sources.add(source);hashes.add(digest);print("OK",category,name,flush=True);break
                except Exception as e: print("skip",category,str(e),flush=True)
            else: failures.append({"category":category,"error":"no eligible candidate"})
        except Exception as e: failures.append({"category":category,"error":str(e)})
        time.sleep(.7)
    out=ROOT/"dist";out.mkdir(exist_ok=True)
    (out/"environment-candidates.json").write_text(json.dumps({"format":"growthgarden-environment-v1","items":items,"failures":failures},ensure_ascii=False))
    print("TOTAL",len(items),"NEW",len(items)-len(old["items"]),"FAILURES",len(failures),flush=True)
if __name__=="__main__":main()
