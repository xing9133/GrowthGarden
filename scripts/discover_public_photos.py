"""Discover licensed Commons JPEG photographs for vocabulary; never auto-approve."""
import json, re, html, time, hashlib, io, base64
from pathlib import Path
from urllib.parse import urlencode, urlparse, quote
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from PIL import Image,ImageOps
from build_photo_pack import ROOT,UA
API="https://commons.wikimedia.org/w/api.php"
QUERIES={
"fire":"fire engine China","ambulance":"ambulance China","policecar":"police car China","bus":"city bus China","garbage":"garbage truck China","train":"China passenger train locomotive","highspeed":"China CR400 high speed train","truck":"cargo truck","plane":"passenger airplane","bike":"bicycle","motorcycle":"motorcycle","taxi":"taxi China","car":"passenger car","helicopter":"helicopter","subway":"metro train China","excavator":"excavator","bulldozer":"bulldozer","roadroller":"road roller","crane":"construction crane","cementmixer":"concrete mixer truck","forklift":"forklift","schoolbus":"school bus","deliveryvan":"delivery van","ferry":"passenger ferry",
"firefighter":"firefighter uniform firefighting","doctor":"adult doctor medical examination","police":"police officer uniform China","cook":"chef cooking kitchen","teacher":"adult teacher classroom","courier":"parcel delivery worker","reporter":"reporter microphone interview","farmer":"farmer field agriculture","nurse":"adult nurse hospital","vet":"veterinarian examining animal","pilot":"airline pilot uniform","builder":"construction worker hard hat","mechanic":"mechanic repairing car","dentist":"dentist dental clinic","hairdresser":"hairdresser adult salon","sanitationworker":"street sanitation worker","busdriver":"bus driver","cashier":"cashier checkout",
"cat":"domestic cat","dog":"domestic dog","rabbit":"rabbit animal","chicken":"domestic chicken rooster","duck":"domestic duck","cow":"dairy cow","horse":"horse animal","sheep":"sheep animal","frog":"frog animal","bird":"small bird","bee":"honey bee","elephant":"elephant","panda":"giant panda","giraffe":"giraffe","tiger":"tiger animal","butterfly":"butterfly insect",
"apple":"apple fruit","banana":"banana fruit","grape":"grapes fruit","watermelon":"watermelon fruit","pear":"pear fruit","peach":"peach fruit","orange":"orange fruit","strawberry":"strawberry fruit","carrot":"carrot vegetable","broccoli":"broccoli vegetable","tomato":"tomato fruit",
"cup":"drinking cup","chair":"chair furniture","umbrella":"rain umbrella","toothbrush":"toothbrush","scissors":"scissors","book":"open book","clock":"analog clock","door":"wooden door","washer":"washing machine","ac":"air conditioner indoor unit","fridge":"refrigerator","fan":"electric fan","kettle":"water kettle","bowl":"ceramic bowl","plate":"dinner plate","fork":"table fork","spoon":"table spoon","key":"door key","pencil":"pencil","backpack":"school backpack","ball":"football ball","blocks":"wooden toy blocks","towel":"bath towel","soap":"bar soap","river":"river water","rain":"rain falling","wind":"wind blowing trees","grass":"green grass"}
LICENSES={"CC BY-SA 4.0":"https://creativecommons.org/licenses/by-sa/4.0/","CC BY-SA 3.0":"https://creativecommons.org/licenses/by-sa/3.0/","CC0 1.0":"https://creativecommons.org/publicdomain/zero/1.0/"}
class RateLimited(RuntimeError):
    pass

def fetch(url,limit=20_000_000):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":UA}),timeout=25) as f:
                data=f.read(limit+1)
            if len(data)>limit:
                raise ValueError("download too large")
            return data
        except HTTPError as exc:
            if exc.code not in (429,503):
                raise
            delay=exc.headers.get("Retry-After","")
            if delay and not delay.isdigit():
                raise RateLimited("server requested retry at a later date") from exc
            seconds=int(delay) if delay else 5*(attempt+1)
            if seconds>30 or attempt==2:
                raise RateLimited("server rate limit; stop this batch") from exc
            time.sleep(max(2,seconds))
def plain(s):
    return html.unescape(re.sub(r"<[^>]+>","",s)).strip()
def search(q):
    params={"action":"query","format":"json","generator":"search","gsrsearch":q+" filetype:bitmap","gsrnamespace":6,"gsrlimit":20,"prop":"imageinfo","iiprop":"url|mime|size|extmetadata","iiurlwidth":1600,"iiextmetadatafilter":"Artist|LicenseShortName|LicenseUrl","maxlag":5}
    result=json.loads(fetch(API+"?"+urlencode(params),3_000_000))
    if result.get("error",{}).get("code")=="maxlag":
        raise RateLimited("Commons API maxlag")
    if "error" in result:
        raise ValueError(str(result["error"]))
    return sorted(result.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",999))

# Curated original Commons sources from LlamaFarm; metadata is fetched live.
SEED_FILES=[["cat","Black_male_domestic_cat_004.jpg"],["cat","Black_male_domestic_cat_007.jpg"],["fire","AC-130_fire_engine_-_5.jpg"],["fire","Alsager_Carnival_-_vintage_fire_engine_-_Jun_2025.jpg"],["fire","Avia_A31_-_fire_engine_in_Slezské_Rudoltice_(Rosswald).JPG"],["fire","CH_Fire_engine_Berne.jpg"],["fire","FIRE_ENGINE^_-_geograph.org.uk_-_4865105.jpg"],["fire","Fire_Engine_-_geograph.org.uk_-_479766.jpg"],["fire","Fire_engine_-_geograph.org.uk_-_4705111.jpg"],["fire","Fire_engine_ZIL-131_2009_G1.jpg"],["fire","Disneyland-FireEngine01.jpg"],["fire","Nago_Okinawa_Morita-Fire-Fighting-Truck-03.jpg"],["bike","Red_bicycle_(Unsplash).jpg"],["butterfly","Monarch_butterfly_(70387).jpg"]]
def seed_search(word):
    names=[name for w,name in SEED_FILES if w==word]
    if not names: return []
    params={"action":"query","format":"json","titles":"|".join("File:"+n for n in names),"prop":"imageinfo","iiprop":"url|mime|size|extmetadata","iiurlwidth":1600,"iiextmetadatafilter":"Artist|LicenseShortName|LicenseUrl"}
    return list(json.loads(fetch(API+"?"+urlencode(params),2_000_000)).get("query",{}).get("pages",{}).values())

if __name__ == "__main__":
    raise SystemExit("Use publish_photo_catalog.py --online for the binary V3 catalog.")
