const P=require('../planner-engine.js');
const oracle=function oracle(input, mask, target) {
  // Full doubled graph; no use of the one-crossing reduction or base all-pairs distances.
  const c=input.candidates.filter(r=>r.available!==false);
  const z=[...new Set([0,target,...input.measurements.map(r=>r.depth),...c.map(r=>r.depth),...input.profile.flatMap(r=>[r.top,r.bottom])])].sort((a,b)=>a-b);
  const n=z.length,ix=v=>z.indexOf(v),E=[];
  const add=(a,b,w)=>E.push([a,b,w]);
  for(let copy=0;copy<2;copy++){
    const off=copy*n;
    for(let i=0;i<n-1;i++){const a=z[i],b=z[i+1],p=input.profile.find(r=>r.top<=a&&r.bottom>=b);add(off+i,off+i+1,(b-a)/p.vmin*1000);add(off+i+1,off+i,-(b-a)/p.vmax*1000)}
    for(const r of input.measurements){add(off,off+ix(r.depth),r.time+r.error);add(off+ix(r.depth),off,-r.time+r.error)}
  }
  add(0,n,0);add(n,0,0);
  c.forEach((r,i)=>{if(mask&(1<<i)){add(ix(r.depth),n+ix(r.depth),2*r.error);add(n+ix(r.depth),ix(r.depth),2*r.error)}});
  let d=Array(2*n).fill(Infinity);d[n+ix(target)]=0;
  for(let j=0;j<2*n-1;j++){let change=false;for(const [a,b,w] of E)if(d[a]+w<d[b]){d[b]=d[a]+w;change=true}if(!change)break}
  return d[ix(target)]/2;
};
const example={"budget":250,"targets":[{"depth":600,"goal":2},{"depth":1100,"goal":3.5}],"profile":[{"top":0,"bottom":400,"vmin":1800,"vmax":2200},{"top":400,"bottom":900,"vmin":2200,"vmax":2800},{"top":900,"bottom":1500,"vmin":2600,"vmax":3400}],"measurements":[{"depth":400,"time":200,"error":2},{"depth":900,"time":400,"error":2},{"depth":1400,"time":566.667,"error":2}],"candidates":[{"depth":580,"error":0.7,"cost":65,"available":true},{"depth":600,"error":1,"cost":90,"available":true},{"depth":1000,"error":0.5,"cost":80,"available":true},{"depth":1050,"error":0.75,"cost":160,"available":true},{"depth":1100,"error":4,"cost":120,"available":true},{"depth":1080,"error":0.5,"cost":320,"available":true}]};
let seed=20261128;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};let comparisons=0,maxError=0,optChecks=0;const cases=[example];for(let k=0;k<160;k++){const v1=1500+1000*rnd(),v2=2300+1200*rnd(),profile=[{top:0,bottom:500,vmin:v1*.85,vmax:v1*1.15},{top:500,bottom:1200,vmin:v2*.85,vmax:v2*1.15}];const truth=z=>Math.min(z,500)*1000/v1+Math.max(0,z-500)*1000/v2;const measurements=[100,500,950,1200].filter(()=>rnd()>.25).map(depth=>{const error=1+3*rnd();return {depth,time:truth(depth)+(2*rnd()-1)*error,error}});const targets=Array.from({length:3},()=>({depth:Math.floor(rnd()*1201),goal:.2+20*rnd()}));const candidates=Array.from({length:5},()=>({depth:Math.floor(rnd()*1201),error:5*rnd(),cost:Math.floor(rnd()*6),available:rnd()>.15}));cases.push({profile,measurements,targets,candidates,budget:Math.floor(rnd()*12)})}for(const input of cases){const r=P.solve(input);if(!r.ok)throw Error(r.reason);const active=input.candidates.filter(c=>c.available!==false);let ms=Infinity,mr=Infinity;for(let mask=0;mask<(1<<active.length);mask++){let cost=0;active.forEach((c,i)=>{if(mask&(1<<i))cost+=c.cost});const h=input.targets.map((t,j)=>{const e=oracle(input,mask,t.depth),a=Math.min(r.targets[j].before,...r.singleCandidateHalfwidths.filter((_,i)=>mask&(1<<i)).map(c=>c.halfwidths[j]));const er=Math.abs(e-a);if(er>2e-7)throw Error('oracle mismatch');maxError=Math.max(maxError,er);comparisons++;return e});if(h.every((v,j)=>v<input.targets[j].goal-r.tolerance))ms=Math.min(ms,cost);if(h.every((v,j)=>v<=input.targets[j].goal+r.tolerance))mr=Math.min(mr,cost)}if((r.minimumCostPlan?.cost??Infinity)!==ms||(r.minimumPossibleCost??Infinity)!==mr)throw Error('cost mismatch');optChecks++}console.log(JSON.stringify({scenarios:cases.length,comparisons,optChecks,maxError},null,2));
