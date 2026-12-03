/* Public static application shell only; never intercept personal data or external services. */
const VERSION='3.1.0-alpha.1';
const SCOPE=self.registration.scope;
const PREFIX='growthgarden-shell:'+SCOPE+':';
const CACHE=PREFIX+VERSION;
const SHELL=['index.html','manifest.webmanifest','assets/garden-icon.svg','assets/garden-maskable.svg','assets/symbols/dog.svg','assets/symbols/bike.svg','assets/symbols/shirt.svg','assets/symbols/phone.svg','assets/symbols/draw.svg','assets/symbols/credits.json','assets/audio/animal-sounds.json','assets/comics/sf-apple-1.jpg','assets/comics/sf-apple-2.jpg','assets/comics/sf-apple-3.jpg','assets/comics/sf-blocks-1.jpg','assets/comics/sf-blocks-2.jpg','assets/comics/sf-blocks-3.jpg','assets/comics/sf-flower-1.jpg','assets/comics/sf-flower-2.jpg','assets/comics/sf-flower-3.jpg','assets/comics/sf-paint-1.jpg','assets/comics/sf-paint-2.jpg','assets/comics/sf-paint-3.jpg','assets/comics/sf-brush-1.jpg','assets/comics/sf-brush-2.jpg','assets/comics/sf-brush-3.jpg','assets/comics/sf-rain-1.jpg','assets/comics/sf-rain-2.jpg','assets/comics/sf-rain-3.jpg','assets/comics/sf-school-1.jpg','assets/comics/sf-school-2.jpg','assets/comics/sf-school-3.jpg','assets/comics/sf-delivery-1.jpg','assets/comics/sf-delivery-2.jpg','assets/comics/sf-delivery-3.jpg','assets/comics/sf-ball-1.jpg','assets/comics/sf-ball-2.jpg','assets/comics/sf-ball-3.jpg','assets/comics/sf-help-1.jpg','assets/comics/sf-help-2.jpg','assets/comics/sf-help-3.jpg','assets/comics/sf-library-1.jpg','assets/comics/sf-library-2.jpg','assets/comics/sf-library-3.jpg','assets/comics/sf-coat-1.jpg','assets/comics/sf-coat-2.jpg','assets/comics/sf-coat-3.jpg','assets/comics/sf-clarify-1.jpg','assets/comics/sf-clarify-2.jpg','assets/comics/sf-clarify-3.jpg','assets/comics/sf-waterbreak-1.jpg','assets/comics/sf-waterbreak-2.jpg','assets/comics/sf-waterbreak-3.jpg','assets/comics/sf-tidyteam-1.jpg','assets/comics/sf-tidyteam-2.jpg','assets/comics/sf-tidyteam-3.jpg','assets/comics/sf-pencils-1.jpg','assets/comics/sf-pencils-2.jpg','assets/comics/sf-pencils-3.jpg','assets/comics/sf-greet-1.jpg','assets/comics/sf-greet-2.jpg','assets/comics/sf-greet-3.jpg','assets/comics/sf-turntoy-1.jpg','assets/comics/sf-turntoy-2.jpg','assets/comics/sf-turntoy-3.jpg','assets/comics/sf-quietplace-1.jpg','assets/comics/sf-quietplace-2.jpg','assets/comics/sf-quietplace-3.jpg','assets/comics/sf-spillwater-1.jpg','assets/comics/sf-spillwater-2.jpg','assets/comics/sf-spillwater-3.jpg','assets/comics/sf-handwash-1.jpg','assets/comics/sf-handwash-2.jpg','assets/comics/sf-handwash-3.jpg','assets/comics/sf-socks-1.jpg','assets/comics/sf-socks-2.jpg','assets/comics/sf-socks-3.jpg','assets/comics/sf-lunch-1.jpg','assets/comics/sf-lunch-2.jpg','assets/comics/sf-lunch-3.jpg','assets/comics/sf-bedtime-1.jpg','assets/comics/sf-bedtime-2.jpg','assets/comics/sf-bedtime-3.jpg','assets/comics/sf-fruitpeel-1.jpg','assets/comics/sf-fruitpeel-2.jpg','assets/comics/sf-fruitpeel-3.jpg','assets/comics/sf-shoes-1.jpg','assets/comics/sf-shoes-2.jpg','assets/comics/sf-shoes-3.jpg','assets/comics/sf-seat-1.jpg','assets/comics/sf-seat-2.jpg','assets/comics/sf-seat-3.jpg','assets/comics/sf-artclass-1.jpg','assets/comics/sf-artclass-2.jpg','assets/comics/sf-artclass-3.jpg','assets/comics/sf-lineup-1.jpg','assets/comics/sf-lineup-2.jpg','assets/comics/sf-lineup-3.jpg','assets/comics/sf-choiceclass-1.jpg','assets/comics/sf-choiceclass-2.jpg','assets/comics/sf-choiceclass-3.jpg','assets/comics/sf-songclass-1.jpg','assets/comics/sf-songclass-2.jpg','assets/comics/sf-songclass-3.jpg','assets/comics/sf-lostbag-1.jpg','assets/comics/sf-lostbag-2.jpg','assets/comics/sf-lostbag-3.jpg','assets/comics/sf-showwork-1.jpg','assets/comics/sf-showwork-2.jpg','assets/comics/sf-showwork-3.jpg','assets/comics/sf-buildbridge-1.jpg','assets/comics/sf-buildbridge-2.jpg','assets/comics/sf-buildbridge-3.jpg','assets/comics/sf-comfortfriend-1.jpg','assets/comics/sf-comfortfriend-2.jpg','assets/comics/sf-comfortfriend-3.jpg','assets/comics/sf-joinplay-1.jpg','assets/comics/sf-joinplay-2.jpg','assets/comics/sf-joinplay-3.jpg','assets/comics/sf-offerhelp-1.jpg','assets/comics/sf-offerhelp-2.jpg','assets/comics/sf-offerhelp-3.jpg','assets/comics/sf-differentgame-1.jpg','assets/comics/sf-differentgame-2.jpg','assets/comics/sf-differentgame-3.jpg','assets/comics/sf-returntoy-1.jpg','assets/comics/sf-returntoy-2.jpg','assets/comics/sf-returntoy-3.jpg','assets/comics/sf-needbreak-1.jpg','assets/comics/sf-needbreak-2.jpg','assets/comics/sf-needbreak-3.jpg','assets/comics/sf-toiletneed-1.jpg','assets/comics/sf-toiletneed-2.jpg','assets/comics/sf-toiletneed-3.jpg','assets/comics/sf-notwant-1.jpg','assets/comics/sf-notwant-2.jpg','assets/comics/sf-notwant-3.jpg','assets/comics/sf-misshome-1.jpg','assets/comics/sf-misshome-2.jpg','assets/comics/sf-misshome-3.jpg','assets/comics/sf-frustration-1.jpg','assets/comics/sf-frustration-2.jpg','assets/comics/sf-frustration-3.jpg','assets/comics/sf-happynews-1.jpg','assets/comics/sf-happynews-2.jpg','assets/comics/sf-happynews-3.jpg','assets/comics/sf-newroom-1.jpg','assets/comics/sf-newroom-2.jpg','assets/comics/sf-newroom-3.jpg','assets/comics/sf-brokencrayon-1.jpg','assets/comics/sf-brokencrayon-2.jpg','assets/comics/sf-brokencrayon-3.jpg','assets/comics/sf-wrongbox-1.jpg','assets/comics/sf-wrongbox-2.jpg','assets/comics/sf-wrongbox-3.jpg','assets/comics/sf-rainplan-1.jpg','assets/comics/sf-rainplan-2.jpg','assets/comics/sf-rainplan-3.jpg','assets/comics/sf-missingpiece-1.jpg','assets/comics/sf-missingpiece-2.jpg','assets/comics/sf-missingpiece-3.jpg','assets/audio/environment-candidates.json'].map(p=>new URL(p,SCOPE).href);
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const cache=await caches.open(CACHE);
 try{await cache.addAll(SHELL.map(url=>new Request(url,{cache:'reload'})))}catch(error){await caches.delete(CACHE);throw error}
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 for(const key of await caches.keys())if(key.startsWith(PREFIX)&&key!==CACHE)await caches.delete(key);
 await self.clients.claim();
})()));
self.addEventListener('message',event=>{
 if(event.data?.type==='ACTIVATE_UPDATE')event.waitUntil(self.skipWaiting());
 if(event.data?.type==='CHECK_OFFLINE')event.waitUntil((async()=>{
  const cache=await caches.open(CACHE);
  const ready=(await Promise.all(SHELL.map(url=>cache.match(url)))).every(Boolean);
  event.ports?.[0]?.postMessage({ready,version:VERSION});
 })());
});

// Independent, bounded cache: no public photo files are required for shell installation.
const PHOTO_CACHE='growthgarden-public-photos:'+SCOPE+':v1';
const PHOTO_ROOT=new URL('assets/photos/v3/',SCOPE).href;
const PHOTO_LIMITS={thumb:300,packs:180,full:12};
let photoCacheWrite=Promise.resolve();
function publicPhotoKind(url){
 if(!url.href.startsWith(PHOTO_ROOT)||url.search||url.hash)return null;
 const p=url.href.slice(PHOTO_ROOT.length);
 if(p==='catalog.json')return {kind:'catalog',max:2_000_000};
 const m=p.match(/^(thumb|full)\/([a-f0-9]{64})\.webp$/);
 if(m)return {kind:m[1],sha:m[2],max:m[1]==='thumb'?140000:3000000};
 const s=p.match(/^packs\/[A-Za-z0-9]+-([a-f0-9]{64})\.json$/);
 return s?{kind:'packs',sha:s[1],max:200000}:null;
}
async function cachePublicResponse(cache,url,resp,info){
 if(!resp.ok||resp.type==='opaque'||(resp.url&&resp.url!==url))return;
 const length=Number(resp.headers.get('content-length'));
 if(length>info.max)return;
 const copy=resp.clone(),raw=await copy.arrayBuffer();
 if(raw.byteLength>info.max||!raw.byteLength)return;
 if(info.sha){
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!==info.sha)return;
 }else{
  try{const cat=JSON.parse(new TextDecoder().decode(raw));if(cat.format!=='growthgarden-photo-catalog-v3'||!Array.isArray(cat.packs))return}catch(e){return}
 }
 await cache.put(url,resp.clone());
 if(info.kind!=='catalog'){
  const keys=(await cache.keys()).filter(r=>publicPhotoKind(new URL(r.url))?.kind===info.kind);
  for(const r of keys.slice(0,Math.max(0,keys.length-PHOTO_LIMITS[info.kind])))await cache.delete(r);
 }
}
async function publicPhotoResponse(req,info){
 const cache=await caches.open(PHOTO_CACHE).catch(()=>null);
 if(info.kind!=='catalog'&&cache){const hit=await cache.match(req.url).catch(()=>null);if(hit)return hit}
 try{
  const resp=await fetch(req);
  if(resp.ok&&cache){
   const save=resp.clone();
   photoCacheWrite=photoCacheWrite.catch(()=>{}).then(()=>cachePublicResponse(cache,req.url,save,info));
   await photoCacheWrite.catch(()=>{});
  }
  if(!resp.ok&&resp.status>=500&&info.kind==='catalog'&&cache){const hit=await cache.match(req.url);if(hit)return hit}
  return resp;
 }catch(e){if(cache){const hit=await cache.match(req.url).catch(()=>null);if(hit)return hit}throw e}
}

self.addEventListener('fetch',event=>{
 const req=event.request,url=new URL(req.url);
 if(req.method!=='GET'||url.origin!==new URL(SCOPE).origin||!url.href.startsWith(SCOPE))return;
 // Use only this version's fully installed shell, so updates cannot mix versions.
 if(req.mode==='navigate'&&(url.pathname===new URL(SCOPE).pathname||url.pathname===new URL('index.html',SCOPE).pathname)){
  event.respondWith((async()=>{const cache=await caches.open(CACHE);return await cache.match(SHELL[0])||fetch(req)})());return;
 }
 const photo=publicPhotoKind(url);if(photo){event.respondWith(publicPhotoResponse(req,photo));return;}
 if(!SHELL.includes(url.href))return;
 event.respondWith((async()=>{const cache=await caches.open(CACHE);return await cache.match(url.href)||fetch(req)})());
});
