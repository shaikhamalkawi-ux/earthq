(function(root,factory){'use strict';const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;if(root)root.EarthQIO=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
  'use strict';
  function numeric(text,label){
    const s=String(text).trim().replace(/[٠-٩]/g,c=>String(c.charCodeAt(0)-1632)).replace(/[۰-۹]/g,c=>String(c.charCodeAt(0)-1776)).replace(/٫/g,'.');
    if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(s)||!Number.isFinite(Number(s)))throw Error('قيمة غير صالحة في '+label+'. استخدم رقمًا صريحًا دون وحدة أو فاصل آلاف.');
    return Number(s);
  }
  function parseCSV(text){
    if(typeof text!=='string'||text.length>1048576)throw Error('حجم ملف القياسات أكبر من الحد المسموح (1 MB).');
    const clean=text.replace(/^\uFEFF/,'').trim();
    if(!clean)throw Error('ملف القياسات فارغ.');
    const first=clean.split(/\r?\n/)[0];
    const delimiter=first.includes('\t')?'\t':first.includes(';')?';':',';
    const rows=[];let row=[],field='',quoted=false,closed=false;
    for(let i=0;i<clean.length;i++){
      const c=clean[i];
      if(quoted){if(c==='"'){if(clean[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}else field+=c;continue;}
      if(c==='"'){if(field.trim()||closed)throw Error('تنسيق الاقتباس غير صحيح في CSV.');quoted=true;continue;}
      if(c===delimiter){row.push(field);field='';closed=false;continue;}
      if(c==='\n'||c==='\r'){if(c==='\r'&&clean[i+1]==='\n')i++;row.push(field);if(row.some(x=>x.trim()))rows.push(row);row=[];field='';closed=false;continue;}
      if(closed&&!/\s/.test(c))throw Error('تنسيق CSV غير صحيح بعد حقل مقتبس.');field+=c;
    }
    if(quoted)throw Error('يوجد اقتباس غير مغلق في CSV.');
    row.push(field);if(row.some(x=>x.trim()))rows.push(row);
    const expected=['depth_m','time_ms','error_ms'];
    const headers=rows.shift().map(x=>x.trim().toLowerCase());
    if(headers.length!==3||new Set(headers).size!==3||expected.some(x=>!headers.includes(x)))throw Error('الأعمدة المطلوبة لبئر واحد هي: depth_m,time_ms,error_ms. الزمن وحد الخطأ بالملّي ثانية.');
    if(rows.length===0)throw Error('لا توجد قراءات أسفل عناوين الأعمدة.');
    if(rows.length>100)throw Error('الحد الأقصى 100 قراءة. لم تُحذف أي قراءة أو تُختصر تلقائيًا.');
    return rows.map((r,i)=>{
      if(r.length!==3)throw Error('عدد أعمدة غير صحيح في الصف '+(i+2)+'.');
      const values=expected.map(key=>numeric(r[headers.indexOf(key)],'الصف '+(i+2)+' / '+key));
      if(values.some(x=>x<0))throw Error('القيم السالبة غير مقبولة في الصف '+(i+2)+'.');
      return {depth:values[0],time:values[1],error:values[2]};
    });
  }
  function validateSession(data){
    if(!data||data.schema!=='earthq.session.v1'||!data.input||typeof data.input!=='object')throw Error('هذا ليس ملف حساب earthQ بصيغة مدعومة.');
    const required={depthUnit:'m',timeUnit:'ms',speedUnit:'m/s',timeConvention:'one-way',datum:'T(0)=0',model:'1D vertical fixed path',errorMeaning:'deterministic absolute bounds; not standard deviations'};
    if(!data.assumptions||typeof data.assumptions!=='object'||Object.entries(required).some(([key,value])=>data.assumptions[key]!==value))throw Error('وحدات الملف أو مرجع الزمن غير متوافقة. المطلوب m وms وm/s، وزمن أحادي الاتجاه وT(0)=0. لا يجري تحويل الوحدات تلقائيًا.');
    const d=data.input;
    for(const [key,min,max]of[['profile',1,20],['measurements',0,100],['candidates',0,16]])if(!Array.isArray(d[key])||d[key].length<min||d[key].length>max)throw Error('عدد صفوف غير صالح في '+key+'.');
    const isNumber=x=>typeof x==='number'&&Number.isFinite(x);
    if(!isNumber(d.target)||!isNumber(d.goal)||(d.budget!==null&&d.budget!==undefined&&!isNumber(d.budget)))throw Error('مدخلات الهدف أو الميزانية غير صالحة.');
    const output={target:d.target,goal:d.goal,budget:d.budget??null};
    for(const [key,fields]of[['profile',['top','bottom','vmin','vmax']],['measurements',['depth','time','error']],['candidates',['depth','error','cost']]]){
      output[key]=d[key].map((row,i)=>{
        if(!row||fields.some(k=>!isNumber(row[k])))throw Error('صف غير صالح في '+key+' / '+(i+1)+'.');
        const r=Object.fromEntries(fields.map(k=>[k,row[k]]));
        if(key==='candidates'){if(row.available!==undefined&&typeof row.available!=='boolean')throw Error('حالة توفر خيار القياس يجب أن تكون true أو false.');r.id='C'+(i+1);r.available=row.available!==false;}
        return r;
      });
    }
    return output;
  }
  return Object.freeze({numeric,parseCSV,validateSession});
});
