const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs');
const {webcrypto,createHash}=require('node:crypto');
const path=require('node:path');
const root=path.join(__dirname,'..');
const source=fs.readFileSync(path.join(root,'sw.js'),'utf8');
const manifest=JSON.parse(fs.readFileSync(path.join(root,'manifest.webmanifest'),'utf8'));
function setup(network=async()=>{throw Error('network unavailable')}){
 const scope='https://example.test/GrowthGarden/',prefix='growthgarden-shell:'+scope+':',version=source.match(/VERSION='([^']+)'/)[1],key=prefix+version;
 const handlers={},data=new Map([['other-app-cache',new Map()],[prefix+'old',new Map()]]);
 const caches={open:async k=>{if(!data.has(k))data.set(k,new Map());let entries=data.get(k);return {addAll:async rs=>{for(const req of rs){let name=req.url.slice(scope.length);assert.ok(fs.existsSync(path.join(root,name)),name);entries.set(req.url,'CACHED:'+req.url)}},match:async url=>entries.get(url)?.clone?.()||entries.get(url),put:async (url,resp)=>entries.set(url,resp),keys:async()=>[...entries.keys()].map(url=>({url})),delete:async r=>entries.delete(r.url||r)}},keys:async()=>[...data.keys()],delete:async k=>data.delete(k)};
 let claimed=false,skipped=false,pending;const self={registration:{scope},addEventListener:(n,fn)=>handlers[n]=fn,clients:{claim:async()=>{claimed=true}},skipWaiting:async()=>{skipped=true}};
 class Req{constructor(url,opts){this.url=url;Object.assign(this,opts)}}
 new Function('self','caches','Request','fetch','crypto',source)(self,caches,Req,network,webcrypto);
 const dispatch=async(name,event={})=>{pending=undefined;handlers[name]({...event,waitUntil:p=>{pending=p}});await pending};
 return {scope,prefix,key,version,data,handlers,dispatch,claimed:()=>claimed,skipped:()=>skipped};
}
test('manifest uses relative app scope and every icon exists',()=>{assert.equal(manifest.start_url,'./');assert.equal(manifest.scope,'./');for(const i of manifest.icons)assert.ok(fs.existsSync(path.join(root,i.src)))});
test('install caches all public resources; activate preserves unrelated apps',async()=>{const a=setup();await a.dispatch('install');assert.equal(a.data.get(a.key).size,177);assert.equal(a.skipped(),false);await a.dispatch('activate');assert.ok(a.data.has('other-app-cache'));assert.ok(!a.data.has(a.prefix+'old'));assert.ok(a.claimed());let msg;await a.dispatch('message',{data:{type:'CHECK_OFFLINE'},ports:[{postMessage:x=>{msg=x}}]});assert.equal(msg.ready,true);assert.equal(msg.version,a.version)});
test('offline navigation uses cached shell, no unrelated requests intercepted',async()=>{const a=setup();await a.dispatch('install');let p;let respondWith=x=>{p=x};a.handlers.fetch({request:{url:a.scope,method:'GET',mode:'navigate'},respondWith});assert.equal(await p,'CACHED:'+a.scope+'index.html');for(const req of [{url:'https://example.test/other/',method:'GET',mode:'navigate'},{url:'https://third.test/a',method:'GET'},{url:a.scope+'private.json',method:'GET'},{url:a.scope,method:'POST',mode:'navigate'}]){p=undefined;a.handlers.fetch({request:req,respondWith});assert.equal(p,undefined)}});
test('update activation requires explicit message',async()=>{const a=setup();await a.dispatch('install');assert.equal(a.skipped(),false);await a.dispatch('message',{data:{type:'UNKNOWN'}});assert.equal(a.skipped(),false);await a.dispatch('message',{data:{type:'ACTIVATE_UPDATE'}});assert.equal(a.skipped(),true)});

test('public photo cache is lazy, checks hashes and is independent of shell',async()=>{
 let online=true,calls=0;
 const body=Buffer.from('test-only binary');
 const sha=createHash('sha256').update(body).digest('hex');
 const a=setup(async req=>{calls++;if(!online)throw Error('offline');return new Response(body)});
 await a.dispatch('install');
 assert.equal(calls,0);
 let photo=a.scope+'assets/photos/v3/thumb/'+sha+'.webp';
 let request=async url=>{let p;a.handlers.fetch({request:{url,method:'GET'},respondWith:x=>{p=x}});return p};
 assert.equal(await (await request(photo)).text(),body.toString());
 online=false;
 assert.equal(await (await request(photo)).text(),body.toString());
 online=true;
 let bad=a.scope+'assets/photos/v3/thumb/'+'0'.repeat(64)+'.webp';
 await request(bad);
 online=false;
 await assert.rejects(request(bad));
 assert.equal(await request(a.scope+'assets/photos/v3/private.json'),undefined);
 assert.equal(calls,3);
});
test('public catalog prefers network and falls back to a validated cached catalog',async()=>{
 let online=true,n=1;
 const a=setup(async()=>{if(!online)throw Error('offline');return new Response(JSON.stringify({format:'growthgarden-photo-catalog-v3',packs:[],count:n}))});
 const url=a.scope+'assets/photos/v3/catalog.json';
 async function req(){let p;a.handlers.fetch({request:{url,method:'GET'},respondWith:x=>{p=x}});return (await p).json()}
 assert.equal((await req()).count,1);
 n=2;assert.equal((await req()).count,2);
 online=false;assert.equal((await req()).count,2);
});
