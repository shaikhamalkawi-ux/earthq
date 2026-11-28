const EarthQPortfolio = (function portfolioFactory(){
  'use strict';
  const limits={wells:10,targets:100,candidates:100,measurements:100,profile:40};
  const abs=n=>n<0n?-n:n;
  function gcd(a,b){a=abs(a);b=abs(b);while(b){const t=a%b;a=b;b=t}return a||1n}
  function rat(n,d=1n){if(!d)throw Error('Zero denominator');if(d<0n){n=-n;d=-d}const g=gcd(n,d);return {n:n/g,d:d/g}}
  const ZERO=rat(0n),TWO=rat(2n);
  function parse(v){
    if(typeof v!=='string'&&typeof v!=='number')throw Error('Numeric input required');
    const s=String(v).trim(),m=s.match(/^([+-]?)(\d+)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/);
    if(!m||m[2].length+(m[3]||'').length>24||Math.abs(Number(m[4]||0))>12)throw Error('Use finite decimal values (at most 24 digits, exponent within ±12)');
    let n=BigInt(m[2]+(m[3]||'')),p=(m[3]||'').length-Number(m[4]||0);if(m[1]==='-')n=-n;
    return p>=0?rat(n,10n**BigInt(p)):rat(n*10n**BigInt(-p))
  }
  const add=(a,b)=>rat(a.n*b.d+b.n*a.d,a.d*b.d),sub=(a,b)=>rat(a.n*b.d-b.n*a.d,a.d*b.d),mul=(a,b)=>rat(a.n*b.n,a.d*b.d),div=(a,b)=>rat(a.n*b.d,a.d*b.n),cmp=(a,b)=>a.n*b.d<b.n*a.d?-1:a.n*b.d>b.n*a.d?1:0,ab=a=>rat(abs(a.n),a.d),min=(a,b)=>cmp(a,b)<=0?a:b,max=(a,b)=>cmp(a,b)>=0?a:b;
  const key=a=>a.n.toString()+'/'+a.d.toString();
  function format(a,up=true,places=3){const k=10n**BigInt(places),v=a.n*k;let q=v/a.d,r=v%a.d;if(up&&r>0n)q++;if(!up&&r<0n)q--;const s=abs(q).toString().padStart(places+1,'0');return (q<0n?'-':'')+s.slice(0,-places)+'.'+s.slice(-places)}
  function val(v,name,positive=false){const a=parse(v);if(cmp(a,ZERO)<0||(positive&&a.n===0n))throw Error('Invalid '+name);return a}
  function integer(v,name){if(typeof v!=='number'&&typeof v!=='string')throw Error('Invalid '+name);if(!/^\d+$/.test(String(v).trim()))throw Error('Use nonnegative integer '+name);const n=Number(v);if(!Number.isSafeInteger(n)||n>1e9)throw Error('Invalid '+name);return n}
  function rows(a,name,minN,maxN){if(!Array.isArray(a)||a.length<minN||a.length>maxN)throw Error('Invalid number of '+name);return a}
  function prepare(w){
    const p=rows(w.profile,'layers',1,limits.profile).map(r=>({top:val(r.top,'layer top'),bottom:val(r.bottom,'layer bottom'),vmin:val(r.vmin,'minimum speed',true),vmax:val(r.vmax,'maximum speed',true)})).sort((a,b)=>cmp(a.top,b.top));
    for(let i=0;i<p.length;i++)if(cmp(p[i].top,i?p[i-1].bottom:ZERO)!==0||cmp(p[i].bottom,p[i].top)<=0||cmp(p[i].vmin,p[i].vmax)>0)throw Error('Layers must be contiguous from zero, with valid positive velocity bounds');
    const maxZ=p.at(-1).bottom,thousand=rat(1000n);
    function coordinate(v){
      const z=val(v,'depth');if(cmp(z,maxZ)>0)throw Error('Depth exceeds model coverage');
      let X=ZERO,K=ZERO;
      for(const l of p){const dz=max(ZERO,sub(min(z,l.bottom),l.top));if(dz.n){const lo=div(mul(dz,thousand),l.vmax),hi=div(mul(dz,thousand),l.vmin);X=add(X,div(sub(hi,lo),TWO));K=add(K,div(add(hi,lo),TWO))}}
      return {z,X,K,depth:String(v)}
    }
    const o=[{X:ZERO,f:ZERO,e:ZERO},...rows(w.measurements,'measurements',0,limits.measurements).map(r=>{const x=coordinate(r.depth);return {X:x.X,f:sub(val(r.time,'time'),x.K),e:val(r.error,'measurement error')}})];
    for(let i=0;i<o.length;i++)for(let j=0;j<i;j++)if(cmp(ab(sub(o[i].f,o[j].f)),add(add(o[i].e,o[j].e),ab(sub(o[i].X,o[j].X))))>0)throw Error('Current readings and velocity/error bounds are inconsistent');
    const targets=rows(w.targets,'targets',1,limits.targets).map((r,i)=>{const x=coordinate(r.depth),g=val(r.goal,'target tolerance');let lo=null,hi=null;for(const a of o){const dx=ab(sub(a.X,x.X)),l=sub(sub(a.f,a.e),dx),u=add(add(a.f,a.e),dx);lo=lo===null?l:max(lo,l);hi=hi===null?u:min(hi,u)}return {...x,goal:g,goalText:String(r.goal),id:i+1,base:div(sub(hi,lo),TWO),lower:add(lo,x.K),upper:add(hi,x.K)}});
    const all=rows(w.candidates,'candidates',0,limits.candidates).map((r,i)=>{if(r.available!==undefined&&typeof r.available!=='boolean')throw Error('Invalid availability flag');return {...coordinate(r.depth),error:val(r.error,'candidate error'),errorText:String(r.error),cost:integer(r.cost,'cost'),available:r.available!==false,id:i+1}});
    return {name:String(w.name||'Well').slice(0,80),targets,candidates:all.filter(r=>r.available)};
  }
  function cover(P,s=ZERO){
    const req=P.targets.filter(t=>cmp(t.base,add(t.goal,s))>0).map(t=>({L:sub(t.X,add(t.goal,s)),R:add(t.X,add(t.goal,s)),id:t.id}));
    req.sort((a,b)=>cmp(b.L,a.L)||cmp(a.R,b.R)||a.id-b.id);
    const keep=[];let minR=null;for(const t of req)if(minR===null||cmp(t.R,minR)<0){keep.push(t);minR=t.R}
    keep.reverse();
    const n=keep.length,intervals=[];
    for(const c of P.candidates){const l=sub(c.X,c.error),r=add(c.X,c.error);let first=-1,last=-1;for(let i=0;i<n;i++)if(cmp(keep[i].L,l)<=0&&cmp(r,keep[i].R)<=0){if(first<0)first=i;last=i}if(first>=0){for(let i=first;i<=last;i++)if(cmp(keep[i].L,l)>0||cmp(r,keep[i].R)>0)throw Error('Interval structure invariant failed');intervals.push({first,last,c})}}
    const dp=Array(n+1).fill(null);dp[n]={cost:0,ids:[]};
    for(let i=n-1;i>=0;i--)for(const a of intervals)if(a.first<=i&&i<=a.last&&dp[a.last+1]){const v={cost:a.c.cost+dp[a.last+1].cost,ids:[a.c.id,...dp[a.last+1].ids].sort((x,y)=>x-y)};const b=dp[i];if(!b||v.cost<b.cost||v.cost===b.cost&&v.ids.length<b.ids.length)dp[i]=v}
    return {plan:dp[0],required:req.length,retained:n}
  }
  function halfwidth(t,c){return min(t.base,add(ab(sub(t.X,c.X)),c.error))}
  function widths(P,ids){const selected=P.candidates.filter(c=>ids.includes(c.id));return P.targets.map(t=>selected.reduce((a,c)=>min(a,halfwidth(t,c)),t.base))}
  function solve(input){
    try{
      const P=rows(input.wells,'wells',1,limits.wells).map((w,i)=>{try{return prepare(w)}catch(e){throw Error('Well '+(i+1)+': '+e.message)}}),budget=input.budget==null||input.budget===''?null:integer(input.budget,'budget');
      function cost(s){const a=P.map(p=>cover(p,s)),possible=a.every(r=>r.plan!==null);return {cost:possible?a.reduce((sum,r)=>sum+r.plan.cost,0):null,rows:a}}
      const target=cost(ZERO),hasGoal=target.cost!==null,canAfford=hasGoal&&(budget===null||target.cost<=budget);
      let slack=ZERO,answer=target;
      if(!canAfford){
        const set=new Map([[key(ZERO),ZERO]]);
        const addLevel=(a,g)=>{const d=max(ZERO,sub(a,g));set.set(key(d),d)};
        for(const p of P)for(const t of p.targets){addLevel(t.base,t.goal);for(const c of p.candidates)addLevel(halfwidth(t,c),t.goal)}
        const levels=[...set.values()].sort(cmp);let a=0,b=levels.length-1;
        while(a<b){let m=(a+b)>>1,r=cost(levels[m]);if(r.cost!==null&&(budget===null||r.cost<=budget))b=m;else a=m+1}
        slack=levels[a];answer=cost(slack);
      }
      const status=canAfford?(target.rows.every(r=>r.plan.ids.length===0)?'BASELINE_SUFFICIENT':'PLAN'):hasGoal?'BUDGET_INSUFFICIENT':'NO_AVAILABLE_DESIGN';
      const out=P.map((p,i)=>{const r=answer.rows[i],t=target.rows[i],w=widths(p,r.plan.ids),all=widths(p,p.candidates.map(c=>c.id));return {name:p.name,cost:r.plan.cost,minimumCost:t.plan?.cost??null,required:t.required,retained:t.retained,selected:p.candidates.filter(c=>r.plan.ids.includes(c.id)).map(c=>({id:c.id,depth:c.depth,error:c.errorText,cost:c.cost})),targets:p.targets.map((v,j)=>({id:v.id,depth:v.depth,goal:v.goalText,before:format(v.base),after:format(w[j]),exactAfter:key(w[j]),all:format(all[j]),meets:cmp(w[j],v.goal)<=0,possible:cmp(all[j],v.goal)<=0,lower:format(v.lower,false),upper:format(v.upper,true)}))}});
      return {ok:true,status,budget,cost:answer.cost,minimumCost:target.cost,excess:format(slack),exactExcess:key(slack),wells:out,method:'exact rational input arithmetic; independent-well additive costs; vertical fixed paths'};
    }catch(e){return {ok:false,status:'HOLD',reason:e.message}}
  }
  return {solve,limits};
})();
if(typeof module==='object'&&module.exports)module.exports=EarthQPortfolio;
