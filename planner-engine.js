const EarthQPlanner = (function plannerFactory(){
  'use strict';
  const LIMITS={targets:12,candidates:16,measurements:100,layers:20};
  const fail=(msg)=>{throw Error(msg)};
  function num(x,name,min=0,strict=false){
    if(typeof x!=='number'||!Number.isFinite(x)||(strict?x<=min:x<min))fail('Invalid '+name);
    return x;
  }
  function money(x,name){
    if(!Number.isSafeInteger(x)||x<0||x>1e9)fail('Invalid '+name+' (integer cost units, 0–1,000,000,000)');
    return x;
  }
  function rows(x,name,min,max){if(!Array.isArray(x)||x.length<min||x.length>max)fail('Invalid number of '+name);return x}
  function solve(input){
    try {
      const p=rows(input.profile,'layers',1,20).map(r=>({top:num(r.top,'layer top'),bottom:num(r.bottom,'layer bottom'),vmin:num(r.vmin,'minimum speed',0,true),vmax:num(r.vmax,'maximum speed',0,true)})).sort((a,b)=>a.top-b.top);
      for(let i=0;i<p.length;i++){const a=p[i];if(a.bottom<=a.top||a.vmin>a.vmax||a.top!==(i?p[i-1].bottom:0))fail('Layers must be positive, contiguous and start at 0 m; vmin ≤ vmax.')}
      const maxDepth=p.at(-1).bottom;
      const z=(x,name)=>{num(x,name);if(x>maxDepth)fail(name+' exceeds profile depth');return x};
      const targets=rows(input.targets,'targets',1,12).map((r,i)=>({id:i+1,depth:z(r.depth,'target depth'),goal:num(r.goal,'target half-width',0,true)}));
      const m=rows(input.measurements,'measurements',0,100).map(r=>({depth:z(r.depth,'reading depth'),time:num(r.time,'reading time'),error:num(r.error,'reading error')}));
      const all=rows(input.candidates,'candidates',0,16).map((r,i)=>{if(r.available!==undefined&&typeof r.available!=='boolean')fail('Invalid availability');return {id:i+1,depth:z(r.depth,'candidate depth'),error:num(r.error,'candidate error'),cost:money(r.cost,'cost'),available:r.available!==false}});
      const c=all.filter(r=>r.available),budget=input.budget==null?null:money(input.budget,'budget');
      const depths=[...new Set([0,...targets.map(r=>r.depth),...m.map(r=>r.depth),...c.map(r=>r.depth)])].sort((a,b)=>a-b),n=depths.length,idx=new Map(depths.map((d,i)=>[d,i]));
      function integral(a,b){
        let lo=0,hi=0;
        for(const l of p){const q=Math.max(0,Math.min(b,l.bottom)-Math.max(a,l.top));lo+=q*1000/l.vmax;hi+=q*1000/l.vmin}
        if(!Number.isFinite(lo)||!Number.isFinite(hi)||hi>1e12)fail('Numerical range exceeded');return [lo,hi];
      }
      const d=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?0:Infinity));
      let scale=Math.max(1,integral(0,maxDepth)[1],...m.map(r=>r.time+r.error),...c.map(r=>2*r.error));
      if(!Number.isFinite(scale)||scale>1e12)fail('Numerical range exceeded');
      const tol=Math.max(1e-9,64*Number.EPSILON*(n+1)*scale);
      for(let i=0;i<n-1;i++){const [lo,hi]=integral(depths[i],depths[i+1]);d[i][i+1]=hi;d[i+1][i]=-lo}
      for(const r of m){const i=idx.get(r.depth);d[0][i]=Math.min(d[0][i],r.time+r.error);d[i][0]=Math.min(d[i][0],-r.time+r.error)}
      for(let k=0;k<n;k++){
        for(let i=0;i<n;i++){if(!Number.isFinite(d[i][k]))continue;for(let j=0;j<n;j++){const a=d[i][k]+d[k][j];if(a<d[i][j])d[i][j]=a}}
        if(d.some((r,i)=>r[i]<-tol))return {ok:false,status:'HOLD',reason:'Current readings contradict the geological and measurement bounds.'}
      }
      if(d.some((r,i)=>r[i]<0))return {ok:false,status:'HOLD',reason:'Numerical consistency is unresolved near zero.'};
      const tt=targets.map(t=>{const j=idx.get(t.depth),lo=-d[j][0],hi=d[0][j];if(!Number.isFinite(lo)||!Number.isFinite(hi)||hi<lo)fail('Numerical consistency is unresolved');return {...t,lower:lo,upper:hi,before:(hi-lo)/2}});
      const h=c.map(r=>tt.map(t=>{const i=idx.get(r.depth),j=idx.get(t.depth),v=(d[j][i]+2*r.error+d[i][j])/2;if(!Number.isFinite(v)||v<0)fail('Numerical consistency is unresolved');return Math.min(t.before,v)}));
      const classify=(x,g)=>x<g-tol?'meets':x>g+tol?'exceeds':'borderline';
      let strictAll=null,relaxedAll=null,strictBudget=null,relaxedBudget=null,bestBudget=null,count=0,affordableCount=0;
      function costOrder(a,b){return a.cost-b.cost||a.count-b.count||a.mask-b.mask}
      function cheaper(a,b){return b===null||costOrder(a,b)<0}
      function fallbackBetter(a,b){return b===null||a.excess<b.excess-tol||(Math.abs(a.excess-b.excess)<=tol&&costOrder(a,b)<0)}
      function rec(i,mask,cost,k,widths){
        if(i<c.length){rec(i+1,mask,cost,k,widths);rec(i+1,mask|(1<<i),cost+c[i].cost,k+1,widths.map((v,j)=>Math.min(v,h[i][j])));return}
        count++;
        const states=widths.map((v,j)=>classify(v,tt[j].goal)),strict=states.every(s=>s==='meets'),relaxed=states.every(s=>s!=='exceeds');
        const item={mask,cost,count:k,halfwidths:widths,states,excess:Math.max(0,...widths.map((v,j)=>v-tt[j].goal))};
        if(strict&&cheaper(item,strictAll))strictAll=item;
        if(relaxed&&cheaper(item,relaxedAll))relaxedAll=item;
        if(budget===null||cost<=budget){affordableCount++;if(strict&&cheaper(item,strictBudget))strictBudget=item;if(relaxed&&cheaper(item,relaxedBudget))relaxedBudget=item;if(fallbackBetter(item,bestBudget))bestBudget=item}
      }
      rec(0,0,0,0,tt.map(t=>t.before));
      const allHalf=tt.map((t,j)=>Math.min(t.before,...h.map(a=>a[j])));
      let status,selected;
      if(strictBudget){status=strictBudget.count===0?'BASELINE_SUFFICIENT':'PLAN';selected=strictBudget}
      else if(relaxedBudget){status='HOLD';selected=relaxedBudget}
      else if(strictAll){status='BUDGET_INSUFFICIENT';selected=bestBudget}
      else if(relaxedAll){status='HOLD';selected=bestBudget}
      else {status='NO_AVAILABLE_DESIGN';selected=bestBudget}
      const plan=x=>x&&({...x,selected:c.filter((r,i)=>x.mask&(1<<i))});
      return {ok:true,status,targets:tt,candidates:all,selected:plan(selected),minimumCostPlan:plan(strictAll),minimumPossibleCost:relaxedAll?.cost??null,costOptimalResolved:!!strictAll&&strictAll.cost===relaxedAll?.cost,allHalf,allStates:allHalf.map((v,j)=>classify(v,tt[j].goal)),singleCandidateHalfwidths:c.map((r,i)=>({id:r.id,halfwidths:h[i]})),counts:{all:count,affordable:affordableCount},budget,tolerance:tol,model:'1D vertical; fixed T(0)=0; independent hard error boxes; nonadaptive; scalar target midpoint bounds; additive costs'};
    }catch(e){return {ok:false,status:'HOLD',reason:e.message}}
  }
  return {solve,LIMITS};
})();
if(typeof module==='object'&&module.exports)module.exports=EarthQPlanner;
