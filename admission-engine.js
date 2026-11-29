const EarthQAdmission=(function factory(){
'use strict';
const abs=n=>n<0n?-n:n;
function gcd(a,b){a=abs(a);b=abs(b);while(b){let t=a%b;a=b;b=t}return a||1n}
function R(n,d=1n){if(!d)throw Error('Zero denominator');if(d<0n){n=-n;d=-d}let g=gcd(n,d);return {n:n/g,d:d/g}}
const zero=R(0n),two=R(2n),thousand=R(1000n);
function parse(v){if(typeof v!=='number'&&typeof v!=='string')throw Error('Expected decimal input');let m=String(v).trim().match(/^([+-]?)(\d+)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/);if(!m||m[2].length+(m[3]||'').length>24||Math.abs(Number(m[4]||0))>12)throw Error('Use finite decimal inputs, at most 24 digits');let n=BigInt(m[2]+(m[3]||'')),p=(m[3]||'').length-Number(m[4]||0);if(m[1]==='-')n=-n;return p>=0?R(n,10n**BigInt(p)):R(n*10n**BigInt(-p))}
const add=(a,b)=>R(a.n*b.d+b.n*a.d,a.d*b.d),sub=(a,b)=>R(a.n*b.d-b.n*a.d,a.d*b.d),mul=(a,b)=>R(a.n*b.n,a.d*b.d),div=(a,b)=>R(a.n*b.d,a.d*b.n),cmp=(a,b)=>a.n*b.d<b.n*a.d?-1:a.n*b.d>b.n*a.d?1:0,min=(a,b)=>cmp(a,b)<=0?a:b,max=(a,b)=>cmp(a,b)>=0?a:b,A=a=>R(abs(a.n),a.d),key=a=>a.n+'/'+a.d;
function fmt(a,up){let v=a.n*1000n,q=v/a.d,r=v%a.d;if(up&&r>0n)q++;if(!up&&r<0n)q--;let s=abs(q).toString().padStart(4,'0');return (q<0n?'-':'')+s.slice(0,-3)+'.'+s.slice(-3)}
function nonneg(v){let a=parse(v);if(a.n<0n)throw Error('Negative depth or error');return a}
function compute(inp){
try{
if(!inp||!Array.isArray(inp.rows)||inp.rows.length<1||inp.rows.length>150)throw Error('1 to 150 records required');
let vm=parse(inp.vmin),vx=parse(inp.vmax);if(vm.n<=0n||cmp(vm,vx)>0)throw Error('Invalid velocity range');
if(!['free','fixed'].includes(inp.datum))throw Error('Choose time datum');
let lo=div(thousand,vx),hi=div(thousand,vm),mid=div(add(lo,hi),two),scale=div(sub(hi,lo),two),zt=nonneg(inp.target),goal=nonneg(inp.goal),seen=new Set();
let rows=inp.rows.map((r,i)=>{let id=String(r.id??(i+1)).trim();if(!id||seen.has(id)||id.length>80)throw Error('Unique nonempty record IDs required');seen.add(id);let z=nonneg(r.depth),y=parse(r.time),e=nonneg(r.error),x=mul(z,scale),f=sub(y,mul(z,mid));return{id,z,y,e,x,a:sub(f,e),b:add(f,e)}});
const n=rows.length,fixed=inp.datum==='fixed';
let M=rows.map(r=>rows.map(s=>cmp(r.a,add(s.b,A(sub(r.x,s.x))))>0));
const eligible=rows.map((_,i)=>i).filter(i=>!fixed||cmp(rows[i].a,rows[i].x)<=0&&cmp(rows[i].b,sub(zero,rows[i].x))>=0);
const cache=new Map();
function match(I,want=false){let k=I.join(',');if(!want&&cache.has(k))return cache.get(k);
let right=new Int32Array(n).fill(-1),left=new Int32Array(n).fill(-1),count=0,stamp=0,vis=new Int32Array(n);
function dfs(i){for(let j of I){if(!M[i][j]||vis[j]===stamp)continue;vis[j]=stamp;if(right[j]===-1||dfs(right[j])){right[j]=i;left[i]=j;return true}}return false}
for(let i of I){stamp++;if(dfs(i))count++}
let w=I.length-count;cache.set(k,w);if(!want)return w;
let L=new Set(I.filter(i=>left[i]===-1)),Q=[...L],B=new Set();while(Q.length){let i=Q.pop();for(let j of I)if(M[i][j]&&j!==left[i]&&!B.has(j)){B.add(j);if(right[j]>=0&&!L.has(right[j])){L.add(right[j]);Q.push(right[j])}}}
let ids=I.filter(i=>L.has(i)&&!B.has(i));if(ids.length!==w||ids.some(i=>ids.some(j=>M[i][j])))throw Error('Internal witness failure');return{w,ids}
}
const w=match(eligible),k=inp.k===''||inp.k==null?w:Number(inp.k);
if(inp.k!==''&&inp.k!=null&&(!/^\d+$/.test(String(inp.k))||!Number.isSafeInteger(k)||k<1||k>n))throw Error('Invalid retained count');
const single=match(eligible,true).ids;
let x=mul(zt,scale),b=mul(zt,mid),bounds=rows.map(r=>{let d=A(sub(x,r.x)),l=add(sub(r.a,d),b),u=add(add(r.b,d),b);if(fixed){l=max(l,mul(zt,lo));u=min(u,mul(zt,hi))}return[l,u]});
let E=new Map();for(let i of eligible){let[l,u]=bounds[i];if(cmp(l,u)<=0){E.set(key(l),l);E.set(key(u),u)}}let points=[...E.values()].sort(cmp),cells=[],U=[];
let active=q=>eligible.filter(i=>cmp(bounds[i][0],q)<=0&&cmp(q,bounds[i][1])<=0);
if(k>=1&&k<=w){for(let i=0;i<points.length;i++){let p=points[i];if(match(active(p))>=k)cells.push([p,p]);if(i+1<points.length&&match(active(div(add(p,points[i+1]),two)))>=k)cells.push([p,points[i+1]])}
for(let [l,u]of cells){if(U.length&&cmp(l,U.at(-1)[1])<=0)U.at(-1)[1]=max(U.at(-1)[1],u);else U.push([l,u])}
if(!U.length)throw Error('Internal projection failure')}
let labels=rows.map((r,i)=>{if(!eligible.includes(i))return{id:r.id,label:'datum_conflict'};let rest=eligible.filter(j=>j!==i),inc=1+match(rest.filter(j=>!M[i][j]&&!M[j][i])),exc=match(rest);return{id:r.id,label:inc<w?'never_in_maximum':exc<w?'in_every_maximum':'optional',include:inc,exclude:exc}});
let half=U.length?div(sub(U.at(-1)[1],U[0][0]),two):null;
let singleHalf=single.length?div(sub(single.map(i=>bounds[i][1]).reduce(min),single.map(i=>bounds[i][0]).reduce(max)),two):null;
let missing=['source','clock','column','depthReference','boundEvidence','identityEvidence'].filter(x=>typeof inp.evidence?.[x]!=='string'||!inp.evidence[x].trim());
let status=w<n?'HOLD_CONFLICT':missing.length||!fixed?'HOLD_METADATA':'CONSISTENT_MANUAL_REVIEW';
return{ok:true,status,metadataMissing:missing,datum:inp.datum,n,maxCompatible:w,minReview:n-w,k,feasible:k>=1&&k<=w,labels,singleWitness:single.map(i=>rows[i].id),singleHalf:singleHalf===null?null:fmt(singleHalf,true),singleHalfExact:singleHalf===null?null:key(singleHalf),half:half===null?null:fmt(half,true),halfExact:half===null?null:key(half),components:U.map(([l,u])=>({lower:fmt(l,false),upper:fmt(u,true),exactLower:key(l),exactUpper:key(u),lowerWitness:match(active(l),true).ids.map(i=>rows[i].id),upperWitness:match(active(u),true).ids.map(i=>rows[i].id)})),meets:half!==null&&cmp(half,goal)<=0,mayPlan:false,method:'Exact conditional review diagnostic, not independent physical admission; no automated deletion or planner transfer'};
}catch(e){return{ok:false,status:'HOLD_INVALID',reason:String(e.message),mayPlan:false}}}
return{compute};
})();
if(typeof module==="object"&&module.exports)module.exports=EarthQAdmission;
