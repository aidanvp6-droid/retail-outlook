// Exercise the exact embedded dashboard code without requiring browser libraries.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync('Retail-Outlook.html','utf8');
const elements={},document={querySelectorAll:()=>[],querySelector:k=>elements[k]??={clientWidth:670}};
const code=html.split('<script>')[1].split('</script>')[0];
const ctx=vm.createContext({document,window:{},console});
const run=s=>vm.runInContext(s,ctx);
run(code);assert.match(elements['#main'].innerHTML,/Retail sales outlook/);
for(let sector of run('sectors')){
 run('sector='+JSON.stringify(sector)+';overview();results()');
 assert.match(elements['#main'].innerHTML,/102 forecast errors/);
 assert(!elements['.plot'].innerHTML.includes('NaN'));
}
run('stock()');
const initial=run("plan()");assert.equal(initial.reduce((s,i)=>s+i.gap,0),265);assert.equal(initial.reduce((s,i)=>s+i.spend,0),29968);
console.log(elements['#calc'].innerHTML.split('</div><div class="card">')[0].replace(/<[^>]*>/g,' '));
for(const b of [0,500,15000,30000,90000]){
 const a=run('settings.budget='+b+';plan()');
 assert(a.reduce((s,i)=>s+i.spend,0)<=b);
 assert(a.every(i=>i.order%i.pack===0));
 assert(a.every(i=>i.target===Math.floor((i.demand*110+99)/100)));
 if(!b)assert(a.every(i=>!i.order));
 if(b===90000)assert(a.every(i=>!i.gap));
}
// Check optimality and tie-breaking by exhaustive enumeration on a small instance.
run('D.inventory=D.inventory.slice(0,3)');
for(const b of [0,1200,3500,5350]){
 const a=run('settings.budget='+b+';plan()');
 let best=-1,least=Infinity;
 function search(i,cost,val){
  if(cost>b)return;
  if(i===a.length){if(val>best||(val===best&&cost<least)){best=val;least=cost}return}
  const r=a[i];for(let q=0;q<r.need+r.pack;q+=r.pack)search(i+1,cost+q*r.cost,val+Math.min(q,r.need));
 }
 search(0,0,0);
 assert.equal(best,a.reduce((s,r)=>s+r.need-r.gap,0));
 assert.equal(least,a.reduce((s,r)=>s+r.spend,0));
}
console.log('Dashboard rendering logic, budget, packs and optimality checks passed.')
const full=vm.createContext({document,window:{location:{hash:'#budget'}},console});
const test=s=>vm.runInContext(s,full);
test(code);
assert.equal(test('tab'),'stock');
assert.equal(test("sum(plan(),'gap')"),481);
assert.equal(test("sum(plan(),'marginAtRisk')"),9509);
assert.equal(test("sum(plan(),'unfilled')"),346);
assert.equal(test("sum(basePlan,'marginAtRisk')"),6057);
assert.equal(test("sum(plan(scenarios[2][1]),'gap')"),1084);
assert.equal(test("sum(plan(scenarios[3][1]),'gap')"),346);
for(const c of [0,1,15,25]){
 const rows=test('plan({costChange:'+c+'})');
 assert(rows.reduce((s,r)=>s+Math.round(r.spend*100),0)<=3000000);
 assert(rows.every(x=>x.unfilled<=x.gap && x.holding>=0 && x.marginAtRisk>=0));
}
test("results()");assert.match(elements['#main'].innerHTML,/2.90%/);
console.log("Preset scenarios, pack spending and margin checks passed.");
