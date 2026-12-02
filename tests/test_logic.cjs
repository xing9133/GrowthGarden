// Real application JS executed against a minimal DOM/storage test double.
// Browser behavior is separately covered by tests/test_e2e.py.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {test}=require('node:test');
const source=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
function setup(){
 const els=new Map(),store=new Map();
 const document={getElementById(id){if(!els.has(id))els.set(id,{value:id==='photoWord'?'fire':'',checked:false,innerHTML:'',textContent:''});return els.get(id)},querySelectorAll(){return []}};
 const window={scrollTo(){}};
 const localStorage={getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v)};
 const app=new Function('document','window','localStorage','confirm','alert',source+
 '\nreturn {W,C,I,E,G,L,byId,visualReady,vocabQuestions,comprehensionPool,cognitionPool,lifePool,distinctVisual,db,start,qNow,choose,mark,reviewItems,photoSave,nav,daily,memoryReady,pick,session:()=>session};')(document,window,localStorage,()=>true,()=>{});
 return {app,els,store};
}
test('unique vocabulary and valid question references',()=>{const {app:a}=setup();assert.equal(new Set(a.W.map(w=>w.id)).size,a.W.length);assert.equal(new Set(a.W.map(w=>w.name)).size,a.W.length);assert.ok([...a.C,...a.G].every(q=>q.opts.every(id=>a.byId[id])&&q.opts.includes(q.correct)));assert.ok(a.I.every(q=>q.seq.every(id=>q.opts.includes(id))));let qs=[...a.C,...a.I,...a.E,...a.G,...a.L];assert.equal(new Set(qs.map(q=>q.id)).size,qs.length)});
test('recognition distractors are distinct and visual-ready',()=>{const {app:a}=setup();assert.ok(a.vocabQuestions().every(q=>q.opts.length===3&&q.opts.every(a.visualReady)&&a.distinctVisual(q.opts)))});
test('comprehension levels and spatial diagrams',()=>{const {app:a}=setup();assert.equal(a.comprehensionPool('空间方位','2').length,3);assert.ok(a.comprehensionPool('双重属性','3').length>=2)});
test('wrong then correct produces prompted and review item',()=>{const {app:a}=setup();let q=a.vocabQuestions().find(x=>x.word==='fire');a.start([q],'test');a.choose(q.opts.find(x=>x!==q.correct));a.choose(q.correct);assert.equal(a.db.records.at(-1).status,'prompted');assert.ok(a.reviewItems().some(x=>x.id===q.id))});
test('skipped content is not repeated today',()=>{const {app:a}=setup();let q=a.vocabQuestions().find(x=>x.word==='apple');a.start([q],'test');a.mark('skipped');assert.ok(!a.reviewItems().some(x=>x.id===q.id));assert.equal(a.pick([q],1).length,0)});
test('local photo activation and storage',()=>{const {app:a,store}=setup();assert.equal(a.visualReady('garbage'),false);a.photoSave('garbage',['data:image/jpeg;base64,YQ==']);assert.equal(a.visualReady('garbage'),true);assert.equal(JSON.parse(store.get('growthGarden-photos-v1')).garbage.length,1)});
test('memory preview hides before responding',()=>{const {app:a,els}=setup();let q=a.cognitionPool('短时记忆','2')[0];a.start([q],'test');assert.ok(els.get('app').innerHTML.includes('我记住了'));assert.ok(!els.get('app').innerHTML.includes('class="opt '));a.memoryReady();assert.ok(!els.get('app').innerHTML.includes('sample-strip'));assert.ok(els.get('app').innerHTML.includes('class="opt '));a.choose(q.correct);assert.equal(a.db.records.at(-1).mode,'cognition')});
test('life activity and parent reports',()=>{const {app:a,els}=setup();a.start([a.lifePool('精细动作','1')[0]],'test');a.mark('prompted');assert.equal(a.db.records.at(-1).mode,'life');a.nav('parent');assert.ok(els.get('app').innerHTML.includes('最近7日练习记录'));assert.ok(els.get('app').innerHTML.includes('本地真实图片库'))});
test('one-question personalized daily session',()=>{const {app:a}=setup();a.db.settings.limit=1;a.db.settings.focus='understand';a.daily();assert.equal(a.session().qs.length,1);assert.equal(a.qNow().mode,'understand')});
