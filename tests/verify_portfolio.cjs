const P=require('../portfolio-engine.js');
const test=function testPortfolio(P){
  const exactProfile=[{top:'0',bottom:'100',vmin:'1000',vmax:'2000'}];
  const w={name:'A',profile:exactProfile,measurements:[{depth:'100',time:'75',error:'0'}],targets:[{depth:'20',goal:'2'},{depth:'80',goal:'2'}],candidates:[{depth:'20',error:'0.5',cost:'3'},{depth:'80',error:'0.5',cost:'4'},{depth:'50',error:'1',cost:'1'}]};
  const base=P.solve({budget:'7',wells:[w]});
  if(!base.ok||base.status!=='PLAN'||base.cost!==7)throw Error('example failed '+JSON.stringify(base));
  let seed=42;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
  function oracle(w,mask){
    const depths=[...new Set([0,...w.measurements.map(m=>+m.depth),...w.targets.map(t=>+t.depth),...w.candidates.map(c=>+c.depth)])].sort((a,b)=>a-b),n=depths.length,ix=x=>depths.indexOf(+x),E=[];
    const a=(i,j,v)=>E.push([i,j,v]);
    for(let cp=0;cp<2;cp++){let o=cp*n;for(let i=0;i<n-1;i++){let dz=depths[i+1]-depths[i];a(o+i,o+i+1,dz);a(o+i+1,o+i,-dz/2)}for(const m of w.measurements){a(o,o+ix(m.depth),+m.time + +m.error);a(o+ix(m.depth),o,-m.time + +m.error)}}
    a(0,n,0);a(n,0,0);let cost=0;
    w.candidates.forEach((c,i)=>{if(mask&(1<<i)){if(c.available===false)throw Error('unavailable');a(ix(c.depth),n+ix(c.depth),2*c.error);a(n+ix(c.depth),ix(c.depth),2*c.error);cost+=+c.cost}});
    let excess=0;
    for(const t of w.targets){const D=Array(2*n).fill(Infinity);D[n+ix(t.depth)]=0;for(let j=0;j<2*n-1;j++){let change=false;for(const [u,v,h]of E)if(D[u]+h<D[v]){D[v]=D[u]+h;change=true}if(!change)break}excess=Math.max(excess,D[ix(t.depth)]/2-t.goal)}
    return [excess,cost];
  }
  function randomWell(){const pick=()=>Math.floor(rnd()*101),e=()=>Math.floor(rnd()*9)/4;return {profile:exactProfile,measurements:[{depth:20,time:15,error:e()},{depth:100,time:75,error:e()}],targets:Array.from({length:3},()=>({depth:pick(),goal:e()})),candidates:Array.from({length:5},()=>({depth:pick(),error:e(),cost:Math.floor(rnd()*6)}))}}
  let cases=0,oraclePlans=0;
  for(let k=0;k<128;k++){const wells=[randomWell(),randomWell()],budget=Math.floor(rnd()*15),got=P.solve({budget,wells});if(!got.ok)throw Error(got.reason);
    let opt=[Infinity,Infinity],minimum=Infinity;
    const v=wells.map(w=>Array.from({length:32},(_,i)=>oracle(w,i)));oraclePlans+=64;
    for(const a of v[0])for(const b of v[1]){const ex=Math.max(a[0],b[0]),c=a[1]+b[1];if(ex===0)minimum=Math.min(minimum,c);if(c<=budget&&(ex<opt[0]||ex===opt[0]&&c<opt[1]))opt=[ex,c]}
    const [n,d]=got.exactExcess.split('/').map(Number);if(n/d!==opt[0]||got.cost!==opt[1]||(got.minimumCost??Infinity)!==minimum)throw Error('oracle mismatch');cases++;
  }
  let edges=0;
  const check=(input,expected)=>{const r=P.solve(input);if(r.status!==expected)throw Error('edge '+expected+' '+JSON.stringify(r));edges++};
  check({wells:[{...w,measurements:[{depth:100,time:1,error:0}]}]},'HOLD');
  check({wells:[w],budget:1},'BUDGET_INSUFFICIENT');
  check({wells:[{...w,candidates:[]}]},'NO_AVAILABLE_DESIGN');
  check({wells:[{...w,targets:[{depth:0,goal:0}]}]},'BASELINE_SUFFICIENT');
  check({wells:[{...w,targets:[{depth:20,goal:'0.5'}],candidates:[{depth:20,error:'0.5',cost:1}]}]},'PLAN');
  check({wells:[{...w,profile:[{top:0,bottom:100,vmin:1000,vmax:1000}],measurements:[{depth:100,time:100,error:0}],targets:[{depth:33,goal:0}]}]},'BASELINE_SUFFICIENT');
  check({wells:[{...w,candidates:[{depth:20,error:1,cost:1.5}]}]},'HOLD');
  return {cases,oraclePlans,edgeChecks:edges,example:base};
};
console.log(JSON.stringify(test(P),null,2));
