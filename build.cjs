/* No dependencies: node build.cjs produces a self-contained GitHub Pages entry. */
const fs=require('node:fs');
const path=require('node:path');
const root=__dirname;
let html=fs.readFileSync(path.join(root,'ui.template.html'),'utf8');
for(const [marker,file]of[['INLINE_STYLE','style.css'],['INLINE_ENGINE','engine.js'],['INLINE_IO','io.js'],['INLINE_APP','app.js']]){
  const content=fs.readFileSync(path.join(root,file),'utf8');
  if(file.endsWith('.js')&&/<\/script/i.test(content))throw Error('Unsafe inline script closing tag in '+file);
  html=html.replace('/* '+marker+' */',()=>content);
}
fs.writeFileSync(path.join(root,'index.html'),html);
fs.mkdirSync(path.join(root,'dist'),{recursive:true});
fs.writeFileSync(path.join(root,'dist','index.html'),html);
console.log('Built index.html ('+Buffer.byteLength(html)+' bytes).');
