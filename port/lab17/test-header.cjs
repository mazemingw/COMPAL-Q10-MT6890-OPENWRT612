const {chromium}=require(process.cwd()+'/out/p17/test/node_modules/playwright-core');
const fs=require('fs'),assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:390,height:830}});
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.setContent('<body><header><div id="indicators"></div></header></body>');
 const src=fs.readFileSync('out/lab17/q10-phone-header.js','utf8');
 assert.equal(src,fs.readFileSync('port/lab17/q10-phone-header.js','utf8'));
 const result=await page.evaluate(async src=>{
  const callbacks=[];
  function E(tag,attrs={},children=[]){
   const el=document.createElement(tag);
   for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);
   el.append(...[].concat(children));return el;
  }
  const b={available:true,charging:true,percent:61,voltage_v:4.03,fastcharging:false};
  const rpc={declare:({method})=>async()=>method==='phone'?{ready:true,battery:b}:{}};
  new Function('E','rpc','poll','L','baseclass',src)(E,rpc,{add:(fn,t)=>callbacks.push([fn,t])},{url:p=>'/'+p},{extend:o=>o});
  const tick=callbacks.find(([_,n])=>n===10)[0];
  const el=document.querySelector('#q10-phone-header a[href="/admin/system/q10-power"] svg');
  const colors=[];
  for(const f of [false,true,false]){
   b.fastcharging=f;await tick();colors.push(getComputedStyle(el).color);
  }
  return colors;
 },src);
 assert.equal(result[1],'rgb(168, 85, 247)');assert.notEqual(result[0],result[1]);assert.equal(result[0],result[2]);
 assert.deepEqual(errors,[]);console.log('PASS phone header normal, purple verified 9 V, normal after release, power link');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
