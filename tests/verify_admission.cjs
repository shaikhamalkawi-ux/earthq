const P=require('../admission-engine.js');
const tests=function tests(P){
let seed=11446,rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},ri=n=>Math.floor(rand()*n);
const rat=v=>{let[n,d]=v.split('/').map(Number);return n/d};
let cases=0,subsets=0,checks=0;
for(let c=0;c<220;c++){let n=1+ri(8),fixed=c%2===0,vmin=1000,vmax=c%5===0?1000:2000,lo=1000/vmax,hi=1000/vmin,z=ri(11),rows=Array.from({length:n},(_,i)=>({id:String(i+1),depth:ri(11),time:ri(25)-4,error:ri(5)/2}));let valid=[];
for(let mask=1;mask<1<<n;mask++){subsets++;let v=rows.filter((_,i)=>mask>>i&1),a=v.concat(fixed?[{depth:0,time:0,error:0}]:[]),ok=true;for(let i=0;i<a.length;i++)for(let j=0;j<a.length;j++){let x=a[i],y=a[j],dz=y.depth-x.depth;if(dz>=0&&(y.time-x.time+x.error+y.error<lo*dz||y.time-x.time-x.error-y.error>hi*dz))ok=false}
if(ok){let l=Math.max(...a.map(r=>r.time-r.error+Math.min(lo*(z-r.depth),hi*(z-r.depth)))),u=Math.min(...a.map(r=>r.time+r.error+Math.max(lo*(z-r.depth),hi*(z-r.depth))));if(l>u)throw Error('oracle');valid.push({k:v.length,l,u})}}
let w=Math.max(0,...valid.map(a=>a.k));
for(let k=1;k<=n;k++){let v=P.compute({rows,vmin,vmax,target:z,goal:2,datum:fixed?'fixed':'free',k});if(!v.ok||v.maxCompatible!==w||v.feasible!==(k<=w)||v.mayPlan!==false)throw Error('status mismatch');let U=[];for(let {l,u} of valid.filter(a=>a.k===k).sort((a,b)=>a.l-b.l||a.u-b.u)){if(U.length&&l<=U.at(-1)[1])U.at(-1)[1]=Math.max(u,U.at(-1)[1]);else U.push([l,u])}let got=v.components.map(r=>[rat(r.exactLower),rat(r.exactUpper)]);if(JSON.stringify(got)!==JSON.stringify(U))throw Error('union mismatch '+JSON.stringify({got,U}));checks++}cases++}
const example={vmin:"1000",vmax:"6000",datum:"free",target:"100",goal:"5",k:"",rows:[{id:"A",depth:"100",time:"50",error:"1"},{id:"B",depth:"100",time:"70",error:"1"}],evidence:{}};
let r=P.compute(example);if(!r.ok||r.maxCompatible!==1||r.components.length!==2||r.halfExact!=='11/1'||r.singleHalfExact!=='1/1'||r.status!=='HOLD_CONFLICT'||r.meets)throw Error('example mismatch');
let good={...example,datum:'fixed',rows:[{id:'A',depth:100,time:50,error:1}],evidence:Object.fromEntries(['source','clock','column','depthReference','boundEvidence','identityEvidence'].map(k=>[k,'user supplied']))};
if(P.compute(good).status!=='CONSISTENT_MANUAL_REVIEW'||P.compute(good).mayPlan!==false||P.compute({...good,evidence:{}}).status!=='HOLD_METADATA'||P.compute({...good,rows:[{id:'A',depth:0,time:1,error:0}]}).maxCompatible!==0||P.compute({...good,rows:[{id:'A',depth:100,time:50,error:-1}]}).ok)throw Error('gate mismatch');
return {cases,subsets,checks,gateChecks:5,example:r};
};
console.log(JSON.stringify(tests(P),null,2));
