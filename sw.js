/* Public static application shell only; never intercept personal data or external services. */
const VERSION='2.9.8';
const SCOPE=self.registration.scope;
const PREFIX='growthgarden-shell:'+SCOPE+':';
const CACHE=PREFIX+VERSION;
const SHELL=['index.html','manifest.webmanifest','assets/garden-icon.svg','assets/garden-maskable.svg','assets/symbols/dog.svg','assets/symbols/bike.svg','assets/symbols/shirt.svg','assets/symbols/phone.svg','assets/symbols/draw.svg','assets/symbols/credits.json','assets/audio/animal-sounds.json','assets/comics/sf-apple-1.jpg','assets/comics/sf-apple-2.jpg','assets/comics/sf-apple-3.jpg','assets/comics/sf-blocks-1.jpg','assets/comics/sf-blocks-2.jpg','assets/comics/sf-blocks-3.jpg','assets/comics/sf-flower-1.jpg','assets/comics/sf-flower-2.jpg','assets/comics/sf-flower-3.jpg','assets/comics/sf-paint-1.jpg','assets/comics/sf-paint-2.jpg','assets/comics/sf-paint-3.jpg','assets/comics/sf-brush-1.jpg','assets/comics/sf-brush-2.jpg','assets/comics/sf-brush-3.jpg','assets/comics/sf-rain-1.jpg','assets/comics/sf-rain-2.jpg','assets/comics/sf-rain-3.jpg','assets/comics/sf-school-1.jpg','assets/comics/sf-school-2.jpg','assets/comics/sf-school-3.jpg','assets/comics/sf-delivery-1.jpg','assets/comics/sf-delivery-2.jpg','assets/comics/sf-delivery-3.jpg','assets/comics/sf-ball-1.jpg','assets/comics/sf-ball-2.jpg','assets/comics/sf-ball-3.jpg','assets/comics/sf-help-1.jpg','assets/comics/sf-help-2.jpg','assets/comics/sf-help-3.jpg','assets/comics/sf-library-1.jpg','assets/comics/sf-library-2.jpg','assets/comics/sf-library-3.jpg','assets/comics/sf-coat-1.jpg','assets/comics/sf-coat-2.jpg','assets/comics/sf-coat-3.jpg','assets/comics/sf-clarify-1.jpg','assets/comics/sf-clarify-2.jpg','assets/comics/sf-clarify-3.jpg','assets/comics/sf-waterbreak-1.jpg','assets/comics/sf-waterbreak-2.jpg','assets/comics/sf-waterbreak-3.jpg','assets/comics/sf-tidyteam-1.jpg','assets/comics/sf-tidyteam-2.jpg','assets/comics/sf-tidyteam-3.jpg','assets/comics/sf-pencils-1.jpg','assets/comics/sf-pencils-2.jpg','assets/comics/sf-pencils-3.jpg','assets/comics/sf-greet-1.jpg','assets/comics/sf-greet-2.jpg','assets/comics/sf-greet-3.jpg','assets/comics/sf-turntoy-1.jpg','assets/comics/sf-turntoy-2.jpg','assets/comics/sf-turntoy-3.jpg','assets/comics/sf-quietplace-1.jpg','assets/comics/sf-quietplace-2.jpg','assets/comics/sf-quietplace-3.jpg','assets/comics/sf-spillwater-1.jpg','assets/comics/sf-spillwater-2.jpg','assets/comics/sf-spillwater-3.jpg','assets/comics/sf-handwash-1.jpg','assets/comics/sf-handwash-2.jpg','assets/comics/sf-handwash-3.jpg','assets/comics/sf-socks-1.jpg','assets/comics/sf-socks-2.jpg','assets/comics/sf-socks-3.jpg','assets/comics/sf-lunch-1.jpg','assets/comics/sf-lunch-2.jpg','assets/comics/sf-lunch-3.jpg','assets/comics/sf-bedtime-1.jpg','assets/comics/sf-bedtime-2.jpg','assets/comics/sf-bedtime-3.jpg','assets/comics/sf-fruitpeel-1.jpg','assets/comics/sf-fruitpeel-2.jpg','assets/comics/sf-fruitpeel-3.jpg','assets/comics/sf-shoes-1.jpg','assets/comics/sf-shoes-2.jpg','assets/comics/sf-shoes-3.jpg','assets/comics/sf-seat-1.jpg','assets/comics/sf-seat-2.jpg','assets/comics/sf-seat-3.jpg','assets/comics/sf-artclass-1.jpg','assets/comics/sf-artclass-2.jpg','assets/comics/sf-artclass-3.jpg','assets/comics/sf-lineup-1.jpg','assets/comics/sf-lineup-2.jpg','assets/comics/sf-lineup-3.jpg','assets/comics/sf-choiceclass-1.jpg','assets/comics/sf-choiceclass-2.jpg','assets/comics/sf-choiceclass-3.jpg','assets/comics/sf-songclass-1.jpg','assets/comics/sf-songclass-2.jpg','assets/comics/sf-songclass-3.jpg','assets/comics/sf-lostbag-1.jpg','assets/comics/sf-lostbag-2.jpg','assets/comics/sf-lostbag-3.jpg','assets/comics/sf-showwork-1.jpg','assets/comics/sf-showwork-2.jpg','assets/comics/sf-showwork-3.jpg','assets/comics/sf-buildbridge-1.jpg','assets/comics/sf-buildbridge-2.jpg','assets/comics/sf-buildbridge-3.jpg','assets/comics/sf-comfortfriend-1.jpg','assets/comics/sf-comfortfriend-2.jpg','assets/comics/sf-comfortfriend-3.jpg'].map(p=>new URL(p,SCOPE).href);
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
self.addEventListener('fetch',event=>{
 const req=event.request,url=new URL(req.url);
 if(req.method!=='GET'||url.origin!==new URL(SCOPE).origin||!url.href.startsWith(SCOPE))return;
 // Use only this version's fully installed shell, so updates cannot mix versions.
 if(req.mode==='navigate'&&(url.pathname===new URL(SCOPE).pathname||url.pathname===new URL('index.html',SCOPE).pathname)){
  event.respondWith((async()=>{const cache=await caches.open(CACHE);return await cache.match(SHELL[0])||fetch(req)})());return;
 }
 if(!SHELL.includes(url.href))return;
 event.respondWith((async()=>{const cache=await caches.open(CACHE);return await cache.match(url.href)||fetch(req)})());
});
