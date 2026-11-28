(function(){
  'use strict';
  const $=id=>document.getElementById(id);
  const EXAMPLE={target:1100,goal:3.5,budget:200,
    profile:[{top:0,bottom:400,vmin:1800,vmax:2200},{top:400,bottom:900,vmin:2200,vmax:2800},{top:900,bottom:1500,vmin:2600,vmax:3400}],
    measurements:[{depth:400,time:200,error:2},{depth:900,time:400,error:2},{depth:1400,time:566.667,error:2}],
    candidates:[{id:'C1',depth:1000,error:.5,cost:80,available:true},{id:'C2',depth:1050,error:.75,cost:160,available:true},{id:'C3',depth:1100,error:4,cost:120,available:true},{id:'C4',depth:1080,error:.5,cost:320,available:true}]};
  let lastInput=null,lastResult=null,dirty=false,source='example';
  const fmt=(n,d=2)=>Number(n).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:0,useGrouping:false});
  const up=(n,d=3)=>fmt(Math.ceil(n*10**d)/10**d,d);
  const down=(n,d=2)=>fmt(Math.floor(n*10**d)/10**d,d);
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const numberInput=(field,value,label,min=0)=>`<input type="number" step="any" min="${min}" inputmode="decimal" dir="ltr" data-field="${field}" value="${Number.isFinite(value)?esc(value):''}" aria-label="${esc(label)}" required>`;
  function notice(text,type='success'){$('notice').textContent=text;$('notice').className='notice '+(type==='error'?'error':type==='warning'?'warning':'');$('notice').hidden=false;}
  function renderMeasurements(rows){
    $('measurementRows').innerHTML=rows.map((r,i)=>`<tr data-row="measurement"><td>${numberInput('depth',r.depth,'عمق القراءة '+(i+1)+' بالمتر')}</td><td>${numberInput('time',r.time,'زمن القراءة '+(i+1)+' بالملّي ثانية')}</td><td>${numberInput('error',r.error,'حد خطأ القراءة '+(i+1)+' بالملّي ثانية')}</td><td><button class="icon-btn" type="button" data-remove="measurement" aria-label="حذف القراءة ${i+1}">×</button></td></tr>`).join('');
  }
  function renderProfile(rows){
    $('profileRows').innerHTML=rows.map((r,i)=>`<div class="profile-row" data-row="profile"><div class="item-heading"><span>الطبقة ${i+1}</span><button class="icon-btn" type="button" data-remove="profile" aria-label="حذف الطبقة ${i+1}">×</button></div><div class="field-grid"><label>من عمق <bdi>m</bdi>${numberInput('top',r.top,'بداية الطبقة '+(i+1)+' بالمتر')}</label><label>إلى عمق <bdi>m</bdi>${numberInput('bottom',r.bottom,'نهاية الطبقة '+(i+1)+' بالمتر')}</label></div><div class="field-grid"><label>أقل سرعة <bdi>m/s</bdi>${numberInput('vmin',r.vmin,'أقل سرعة للطبقة '+(i+1))}</label><label>أعلى سرعة <bdi>m/s</bdi>${numberInput('vmax',r.vmax,'أعلى سرعة للطبقة '+(i+1))}</label></div></div>`).join('');
    $('profileSummary').textContent=rows.length+' طبقات · افتح لمراجعة حدود السرعة';
  }
  function renderCandidates(rows){
    $('candidateRows').innerHTML=rows.map((r,i)=>`<div class="candidate-row${r.available===false?' unavailable':''}" data-row="candidate" data-id="C${i+1}"><div class="item-heading"><label class="availability"><input type="checkbox" data-field="available" ${r.available===false?'':'checked'} aria-label="الخيار ${i+1} متاح">الخيار ${i+1} متاح</label><button class="icon-btn" type="button" data-remove="candidate" aria-label="حذف الخيار ${i+1}">×</button></div><div class="field-grid"><label>العمق <bdi>m</bdi>${numberInput('depth',r.depth,'عمق الخيار '+(i+1)+' بالمتر')}</label><label>دقة الجهاز <bdi>± ms</bdi>${numberInput('error',r.error,'حد خطأ جهاز الخيار '+(i+1))}</label><label>التكلفة${numberInput('cost',r.cost,'تكلفة الخيار '+(i+1))}</label></div></div>`).join('');
  }
  function rawRows(kind,fields){return Array.from(document.querySelectorAll('[data-row="'+kind+'"]'),row=>{
    const obj={};for(const field of fields){const el=row.querySelector('[data-field="'+field+'"]');obj[field]=el.value.trim()===''?NaN:Number(el.value);}
    if(kind==='candidate'){obj.available=row.querySelector('[data-field="available"]').checked;obj.id=row.dataset.id;}return obj;
  });}
  function inputFromForm(){return {target:$('target').value.trim()===''?NaN:Number($('target').value),goal:$('goal').value.trim()===''?NaN:Number($('goal').value),budget:$('budget').value.trim()===''?null:Number($('budget').value),profile:rawRows('profile',['top','bottom','vmin','vmax']),measurements:rawRows('measurement',['depth','time','error']),candidates:rawRows('candidate',['depth','error','cost'])};}
  function setInput(data){$('target').value=data.target;$('goal').value=data.goal;$('budget').value=data.budget??'';renderMeasurements(data.measurements);renderProfile(data.profile);renderCandidates(data.candidates);}
  function markDirty(){
    dirty=true;$('staleNotice').hidden=!(lastResult&&lastResult.ok);$('results').classList.add('is-stale');$('calculateHint').textContent='تغيّرت المدخلات — أعد الحساب.';$('saveSession').disabled=true;$('printReport').disabled=true;
    if(source==='example'){source='custom';$('dataSource').textContent='مدخلات معدّلة';$('sourceDetail').textContent='راجع الوحدات وحدود السرعة قبل استخدام النتيجة.';}
  }
  function fieldArabic(field){
    if(!field)return '';
    const p=field.split('.'),names={target:'عمق الهدف',goal:'الخطأ المقبول',budget:'الميزانية',profile:'الطبقات',measurements:'القراءات',candidates:'خيارات القياس'},f={depth:'العمق',time:'الزمن',error:'حد الخطأ',cost:'التكلفة',top:'بداية الطبقة',bottom:'نهاية الطبقة',vmin:'أقل سرعة',vmax:'أعلى سرعة'};
    return (names[p[0]]||p[0])+(p[1]!==undefined?'، الصف '+(Number(p[1])+1):'')+(p[2]?'، '+(f[p[2]]||p[2]):'');
  }
  function showError(error){
    lastResult=null;dirty=true;
    const messages={INVALID_NUMBER:'أكمل جميع الحقول بأرقام صالحة.',OUT_OF_RANGE:'توجد قيمة خارج المجال المسموح. الأعماق والأخطاء والتكاليف لا تكون سالبة، والسرعات يجب أن تكون موجبة.',MISSING_ROWS:'أضف طبقة واحدة على الأقل تصف السرعة من السطح.',TOO_MANY_ROWS:'عدد الصفوف يتجاوز حد هذه الحاسبة: 100 قراءة، و20 طبقة، و16 خيار قياس.',INVALID_LAYER:'نهاية الطبقة يجب أن تكون أعمق من بدايتها.',INVALID_SPEED_BOUNDS:'أقل سرعة يجب ألا تتجاوز أعلى سرعة.',PROFILE_START:'يجب أن تبدأ أول طبقة من عمق 0 m.',PROFILE_GAP_OR_OVERLAP:'توجد فجوة أو تداخل بين الطبقات. يجب أن تبدأ كل طبقة عند نهاية السابقة تمامًا.',DEPTH_OUTSIDE_PROFILE:'هناك عمق خارج تغطية الطبقات. مدّد حدود النموذج الجيولوجي أو صحّح العمق.',INCONSISTENT_MODEL:'لا يوجد نموذج رأسي يحقق القياسات وحدود السرعة وأخطاء الأجهزة المدخلة معًا.',NUMERICAL_RANGE:'تعذّر حسم الحساب العددي. راجع الوحدات والقيم المدخلة.',INVALID_CANDIDATE_ID:'توجد خيارات مكررة أو غير صالحة.'};
    let text=messages[error.code]||'المدخلات غير صالحة. راجع القيم ثم أعد الحساب.';if(error.field)text+=' الموضع: '+fieldArabic(error.field)+'.';
    if(error.details&&error.code==='INCONSISTENT_MODEL'){const d=error.details;text+=' يظهر تعارض بين عمقي '+fmt(d.firstDepth)+' و'+fmt(d.secondDepth)+' m.';}
    $('errorText').textContent=text;$('errorAdvice').textContent=error.code==='INCONSISTENT_MODEL'?'راجع مرجع الزمن، وتصحيح المسار، ووحدات القياس وحدود الخطأ. لا توسّع الحدود لمجرد الحصول على نتيجة مقبولة.':'لم تُحذف أو تُصحّح أي قيمة تلقائيًا.';
    $('errorBox').hidden=false;$('resultContent').hidden=true;$('staleNotice').hidden=true;$('saveSession').disabled=true;$('printReport').disabled=true;
    if(error.field&&error.field.startsWith('profile'))$('profileDetails').open=true;
  }
  function statusPill(el,text,cls){el.textContent=text;el.className='status-pill '+cls;}
  function drawChart(result,input){
    const W=620,H=350,p={l:61,r:22,t:34,b:42},maxZ=result.meta.maxDepth;
    const maxTime=Math.max(...result.curve.map(x=>x.upper),1)*1.055;
    const x=t=>p.l+(t/maxTime)*(W-p.l-p.r),y=z=>p.t+(z/maxZ)*(H-p.t-p.b);
    const points=result.curve.map(r=>`${x(r.lower)},${y(r.depth)}`).concat(result.curve.slice().reverse().map(r=>`${x(r.upper)},${y(r.depth)}`)).join(' ');
    let svg=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="chartTitle chartDesc"><title id="chartTitle">حدود زمن الوصول مع العمق</title><desc id="chartDesc">النطاق عند عمق ${fmt(input.target)} متر من ${fmt(result.current.lower,4)} إلى ${fmt(result.current.upper,4)} ملّي ثانية. النقاط هي القراءات المدخلة.</desc>`;
    svg+='<text x="61" y="16" fill="#657b89" font-size="12" font-family="Arial,sans-serif">Time (ms)</text><text x="6" y="325" fill="#657b89" font-size="11" font-family="Arial,sans-serif">Depth (m)</text>';
    for(let i=0;i<=5;i++){const tx=maxTime*i/5,z=maxZ*i/5;svg+=`<line x1="${x(tx)}" x2="${x(tx)}" y1="${p.t}" y2="${H-p.b}" stroke="#e8eef3"/><text x="${x(tx)}" y="${H-p.b+21}" text-anchor="middle" fill="#6e818f" font-size="11" font-family="Arial,sans-serif">${fmt(tx,0)}</text><line x1="${p.l}" x2="${W-p.r}" y1="${y(z)}" y2="${y(z)}" stroke="#e8eef3"/><text x="${p.l-10}" y="${y(z)+4}" text-anchor="end" fill="#6e818f" font-size="11" font-family="Arial,sans-serif">${fmt(z,0)}</text>`;}
    svg+=`<polygon points="${points}" fill="#b6dcd8" fill-opacity=".65" stroke="#72b2ab" stroke-width="1.3"/><line x1="${p.l}" x2="${W-p.r}" y1="${y(input.target)}" y2="${y(input.target)}" stroke="#128572" stroke-width="1" stroke-dasharray="5 5"/><line x1="${x(result.current.lower)}" x2="${x(result.current.upper)}" y1="${y(input.target)}" y2="${y(input.target)}" stroke="#0b7d69" stroke-width="7" stroke-linecap="round"><title>نطاق الهدف: ${fmt(result.current.lower,4)}–${fmt(result.current.upper,4)} ms</title></line>`;
    for(const m of input.measurements){svg+=`<g><title>${fmt(m.depth)} m: ${fmt(m.time)} ± ${fmt(m.error)} ms</title><line x1="${x(Math.max(0,m.time-m.error))}" x2="${x(m.time+m.error)}" y1="${y(m.depth)}" y2="${y(m.depth)}" stroke="#12364b" stroke-width="2.5"/><circle cx="${x(m.time)}" cy="${y(m.depth)}" r="4" fill="#12364b" stroke="white" stroke-width="1.5"/></g>`;}
    svg+='</svg>';$('profileChart').innerHTML=svg;
  }
  function renderResult(result,input){
    $('errorBox').hidden=true;$('resultContent').hidden=false;
    const {current}=result,boundary=result.meta.feasibilityStatus!=='feasible';
    statusPill($('currentStatus'),boundary?'تعذّر حسم الاتساق العددي':current.pass?'تحقق الهدف ضمن النموذج':current.status==='borderline'?'على حد الدقة العددية':'يلزم تقليل الغموض',current.pass?'pass':current.status==='borderline'?'uncertain':'fail');
    $('targetLabel').textContent=fmt(input.target)+' m';$('lowerTime').textContent=down(current.lower);$('upperTime').textContent=up(current.upper,2);
    $('currentHalfwidth').textContent='± '+up(current.halfwidth)+' ms';$('goalLabel').textContent='± '+fmt(input.goal,3)+' ms';$('readingCount').textContent=input.measurements.length;
    const choice=boundary?null:(result.cheapestMeetingGoal||result.best);
    $('recommendationMetrics').hidden=!choice||current.pass;
    if(boundary){statusPill($('designStatus'),'الحكم معلّق','uncertain');$('recommendationTitle').textContent='راجع الاتساق العددي للمدخلات';$('recommendationText').textContent='توجد فروق صغيرة قرب حدود الدقة العددية. نعرض القيم للفحص، ونعلّق توصية تحقيق الهدف.';$('choiceExplanation').textContent='لم يُعتمد أي خيار على أنه يحقق الهدف في هذه الحالة.';}
    else if(current.pass){statusPill($('designStatus'),'الحدود الحالية تحقق الهدف','pass');$('recommendationTitle').textContent='لا يلزم قياس إضافي لهذا الهدف';$('recommendationText').textContent='أقصى خطأ حول منتصف النطاق هو ±'+up(current.halfwidth)+' ms، ويحقق الهدف ±'+fmt(input.goal,3)+' ms ضمن الافتراضات المدخلة.';$('choiceExplanation').textContent=input.measurements.length?'يمكنك دراسة تحسين إضافي في الجدول، أو حفظ النتيجة الحالية دون كلفة قياس جديدة.':'لم تُدخل قراءات؛ تعتمد هذه النتيجة بالكامل على حدود السرعة المفترضة.';}
    else if(!choice){statusPill($('designStatus'),'لا يوجد خيار قابل للاختيار','neutral');$('recommendationTitle').textContent='أضف خيارًا متاحًا ضمن الميزانية';$('recommendationText').textContent=result.candidates.length?'الخيارات المتاحة تتجاوز الميزانية المدخلة. راجع التكاليف أو الميزانية.':'لم تُفعّل أي موقع قياس. أضف مواقع ممكنة وحدود دقة أجهزتها.';$('choiceExplanation').textContent='لا تُفترض إمكانية الوصول إلى أي عمق غير موجود ضمن قائمتك.';}
    else{
      const atThreshold=choice.status==='borderline';
      statusPill($('designStatus'),choice.pass?'خيار يحقق الهدف':atThreshold?'على عتبة الهدف — الحكم معلّق':'الهدف غير متحقق بهذه الخيارات',choice.pass?'pass':atThreshold?'uncertain':'fail');
      $('recommendationTitle').textContent=(choice.pass?'الاختيار المقترح: ':atThreshold?'خيار يحتاج مراجعة: ':'أكبر تقليل متاح: ')+'قياس عند '+fmt(choice.depth)+' m';
      $('recommendationText').textContent=choice.pass?'هذا أرخص قياس فردي متاح من قائمتك تأكد حسابيًا تحقيقه للدقة المطلوبة ضمن الميزانية، باستخدام جهاز حد خطئه ±'+fmt(choice.error,3)+' ms.':atThreshold?'هذا الخيار قريب جدًا من حد الخطأ المطلوب، ضمن تسامح الحساب العددي. لا نصنّفه نجاحًا أو فشلًا محسومًا؛ راجع متطلب الدقة وحدود الجهاز قبل اعتماد القرار.':'لا يحقق أي خيار فردي متاح هدف ±'+fmt(input.goal,3)+' ms ضمن الميزانية. هذا الخيار يعطي أضيق نطاق متبقٍ بين الخيارات الممكنة.';
      $('nextHalfwidth').textContent='± '+up(choice.halfwidth)+' ms';$('nextCost').textContent=fmt(choice.cost)+' وحدة';$('reduction').textContent=fmt(choice.reductionPct,1)+'%';
      let explanation='التقييم يوازن دقة الجهاز والمسافة إلى الهدف وحدود السرعة.';
      if(result.best&&result.best.id!==choice.id)explanation='لأضيق نطاق ممكن ضمن الميزانية: خيار '+fmt(result.best.depth)+' m يعطي ±'+up(result.best.halfwidth)+' ms بكلفة '+fmt(result.best.cost)+' وحدة. اخترنا الأرخص الذي يحقق هدفك.';
      else{
        const near=result.candidates.filter(c=>c.affordable).sort((a,b)=>Math.abs(a.depth-input.target)-Math.abs(b.depth-input.target))[0];
        if(near&&near.id!==choice.id&&near.halfwidth>choice.halfwidth+result.meta.numericalTolerance_ms)explanation='الخيار الأقرب عند '+fmt(near.depth)+' m يترك خطأ ±'+up(near.halfwidth)+' ms بسبب دقته المدخلة. قرب الجهاز وحده لا يكفي للاختيار.';
      }
      if(choice.pass&&result.candidates.some(c=>c.affordable&&c.cost<choice.cost&&c.status==='borderline'))explanation+=' يوجد خيار أقل تكلفة على عتبة الدقة؛ الحكم عليه معلّق، ولذلك لم نعدّه خيارًا مؤكدًا.';
      $('choiceExplanation').textContent=explanation;
    }
    const byId=new Map(result.candidates.map(c=>[c.id,c]));
    $('comparisonRows').innerHTML=input.candidates.map(c=>{
      const r=byId.get(c.id),selected=choice&&!current.pass&&choice.id===c.id;
      let label='غير متاح',cls='neutral';if(r){if(!r.affordable)label='خارج الميزانية';else if(boundary||r.status==='borderline'){label='حكم معلّق';cls='uncertain';}else if(r.pass){label='يحقق الهدف';cls='pass';}else{label='لا يحقق الهدف';cls='fail';}}
      return `<tr class="${selected?'selected':(!r||!r.affordable?'muted-row':'')}"><td><bdi>${fmt(c.depth)}</bdi>${selected?'<small class="mini-label">'+(r.status==='borderline'?'للمراجعة':'المقترح')+'</small>':''}</td><td><bdi>${fmt(c.error,3)}</bdi></td><td><bdi>${fmt(c.cost)}</bdi></td><td><bdi>${r?up(r.halfwidth):'—'}</bdi></td><td><span class="status-pill ${cls}">${label}</span></td></tr>`;
    }).join('')||'<tr><td colspan="5">لم تُضف خيارات قياس.</td></tr>';
    $('comparisonNote').textContent='حد الميزانية: '+(input.budget===null?'غير محدد':fmt(input.budget)+' وحدة')+'. «الخطأ المتبقي» نصف عرض نطاق الزمن في أسوأ قراءة مقبلة. حدود النتيجة مقربة للخارج للعرض؛ الحكم يستخدم القيم الكاملة.';
    drawChart(result,input);
    $('saveSession').disabled=false;$('printReport').disabled=false;
  }
  function calculate(scroll=false){
    const input=inputFromForm();
    if(input.candidates.some(c=>['depth','error','cost'].some(k=>!Number.isFinite(c[k])))){showError({code:'INVALID_NUMBER',field:'candidates'});return;}
    const candidateCount=input.candidates.length;
    if(candidateCount>16){showError({code:'TOO_MANY_ROWS',field:'candidates'});return;}
    const t0=performance.now();let result;
    try{result=EarthQEngine.solve({...input,candidates:input.candidates.filter(c=>c.available)});}catch(e){showError({code:'NUMERICAL_RANGE'});return;}
    dirty=false;$('results').classList.remove('is-stale');$('staleNotice').hidden=true;lastInput=input;lastResult=result;
    if(!result.ok){showError(result.error);$('calculateHint').textContent='صحّح المدخلات ثم أعد الحساب.';if(scroll)$('errorBox').scrollIntoView({behavior:'smooth',block:'center'});return;}
    renderResult(result,input);$('calculateHint').textContent='تم تحديث الحساب · '+fmt(performance.now()-t0,0)+' ms';
    if(scroll&&window.innerWidth<801)document.querySelector('.current-panel').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function download(name,text,type){const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);}
  function exportSession(){
    if(dirty||!lastResult?.ok)return;
    const content={schema:'earthq.session.v1',app:'earthQ Checkshot',version:EarthQEngine.version,generatedAt:new Date().toISOString(),dataSource:source,input:lastInput,result:lastResult,assumptions:{model:'1D vertical fixed path',depthUnit:'m',timeUnit:'ms',timeConvention:'one-way',speedUnit:'m/s',datum:'T(0)=0',errorMeaning:'deterministic absolute bounds; not standard deviations',scope:'one additional measurement among listed available candidates',validation:'numerical implementation verification only; no field validation or novelty claim'}};
    download('earthQ-calculation.json',JSON.stringify(content,null,2),'application/json;charset=utf-8');
  }
  $('calculator').addEventListener('submit',e=>{e.preventDefault();$('notice').hidden=true;calculate(true);});
  $('calculator').addEventListener('input',e=>{markDirty();if(e.target.dataset.field==='available')e.target.closest('.candidate-row').classList.toggle('unavailable',!e.target.checked);});
  $('calculator').addEventListener('click',e=>{
    const button=e.target.closest('[data-remove]');if(!button)return;
    const kind=button.dataset.remove;button.closest('[data-row]').remove();
    if(kind==='measurement')renderMeasurements(rawRows('measurement',['depth','time','error']));
    if(kind==='profile')renderProfile(rawRows('profile',['top','bottom','vmin','vmax']));
    if(kind==='candidate')renderCandidates(rawRows('candidate',['depth','error','cost']));markDirty();
  });
  $('addMeasurement').addEventListener('click',()=>{const rows=rawRows('measurement',['depth','time','error']);if(rows.length>=100){notice('الحد الأقصى 100 قراءة.','warning');return;}rows.push({depth:'',time:'',error:''});renderMeasurements(rows);markDirty();$('measurementRows').lastElementChild.querySelector('input').focus();});
  $('addLayer').addEventListener('click',()=>{const rows=rawRows('profile',['top','bottom','vmin','vmax']);if(rows.length>=20){notice('الحد الأقصى 20 طبقة.','warning');return;}rows.push({top:rows.at(-1)?.bottom||0,bottom:'',vmin:'',vmax:''});renderProfile(rows);markDirty();});
  $('addCandidate').addEventListener('click',()=>{const rows=rawRows('candidate',['depth','error','cost']);if(rows.length>=16){notice('الحد الأقصى 16 خيارًا.','warning');return;}rows.push({depth:'',error:'',cost:'',available:true});renderCandidates(rows);markDirty();$('candidateRows').lastElementChild.querySelector('input[type=number]').focus();});
  $('resetExample').addEventListener('click',()=>{setInput(structuredClone(EXAMPLE));source='example';$('dataSource').textContent='مثال تعليمي جاهز';$('sourceDetail').textContent='ابدأ بالنتيجة، ثم جرّب تغيير العمق أو دقة الجهاز.';$('notice').hidden=true;calculate();});
  $('importCsvButton').addEventListener('click',()=>$('csvFile').click());
  $('csvFile').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>1048576)throw Error('الحد الأقصى للملف 1 MB.');const rows=EarthQIO.parseCSV(await file.text());renderMeasurements(rows);source='csv';$('dataSource').textContent='قياسات مستوردة من CSV';$('sourceDetail').textContent='راجع الطبقات والهدف وخيارات القياس لهذا البئر.';markDirty();notice('تم استيراد '+rows.length+' قراءة. راجع حدود السرعة ثم اضغط «احسب وقارن».');}catch(error){notice(error.message,'error');}e.target.value='';});
  $('downloadCsv').addEventListener('click',()=>download('earthQ-example-measurements.csv','depth_m,time_ms,error_ms\n'+EXAMPLE.measurements.map(m=>[m.depth,m.time,m.error].join(',')).join('\n')+'\n','text/csv;charset=utf-8'));
  $('saveSession').addEventListener('click',exportSession);
  $('printReport').addEventListener('click',()=>{if(!dirty&&lastResult?.ok)window.print();});
  $('openSession').addEventListener('click',()=>$('sessionFile').click());
  $('sessionFile').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>1048576)throw Error('الحد الأقصى لملف الحساب 1 MB.');const input=EarthQIO.validateSession(JSON.parse(await file.text()));setInput(input);source='session';$('dataSource').textContent='حساب مستورد';$('sourceDetail').textContent='أُعيد الحساب من المدخلات؛ لم تُعتمد النتائج المخزنة.';calculate();notice('تم فتح المدخلات وإعادة الحساب.');}catch(error){notice(error instanceof SyntaxError?'ملف JSON غير صالح.':error.message,'error');}e.target.value='';});
  $('copyLink').addEventListener('click',async()=>{const url=location.protocol==='file:'?'https://shaikhamalkawi-ux.github.io/earthq/':location.origin+location.pathname;try{await navigator.clipboard.writeText(url);notice('تم نسخ رابط الأداة. الرابط لا يحتوي على بيانات البئر.');}catch(e){notice('رابط الأداة: '+url);}});
  $('helpButton').addEventListener('click',()=>$('helpDialog').showModal());$('closeHelp').addEventListener('click',()=>$('helpDialog').close());$('startUsing').addEventListener('click',()=>$('helpDialog').close());$('helpDialog').addEventListener('click',e=>{if(e.target===$('helpDialog')){const r=$('helpDialog').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('helpDialog').close();}});
  let profileWasOpen=false;
  window.addEventListener('beforeprint',()=>{profileWasOpen=$('profileDetails').open;$('profileDetails').open=true;$('printMeta').textContent=$('dataSource').textContent+' · '+new Date().toISOString()+' · earthQ '+EarthQEngine.version;});
  window.addEventListener('afterprint',()=>{$('profileDetails').open=profileWasOpen;});
  setInput(structuredClone(EXAMPLE));calculate();
})();
