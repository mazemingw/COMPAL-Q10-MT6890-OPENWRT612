const {chromium}=require(process.cwd()+'/out/p17/test/node_modules/playwright-core'),fs=require('fs'),path=require('path');
const read=p=>fs.readFileSync(p,'utf8');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:365,height:780}});
 let failures=[];
 page.on('pageerror',e=>failures.push(e.message));
 await page.route('**/*',r=>{
  const u=new URL(r.request().url()).pathname;
  if(u==='/')return r.fulfill({contentType:'text/html',body:'<!doctype html><meta charset=utf-8><body style="margin:0"></body>'});
  if(!u.startsWith('/air6/'))return r.abort();
  r.fulfill({path:'out/p17'+u});
 });
 await page.goto('http://localhost/');
 await page.evaluate(src=>{
 window.E=function(tag,props,children){
  let el=document.createElement(tag);
  for(let [k,v] of Object.entries(props||{}))if(typeof v==='function')el.addEventListener(k,v);else if(v!=null)el.setAttribute(k,v);
  for(let v of [].concat(children))if(v!=null)el.append(v);
  return el;
 };
 const data={radio:{rsrp:-85.5,rsrq:-4.5,sinr:21,operator:'中国广电',technology:'NR SA',primary:{pci:783,band:41,rat:'NR',frequency_mhz:2524.95000001}},power:{voltage_v:4.1,temperature_c:27,percent:89,vbus_uv:8900000},traffic:{dev:'ccmni0',rx:30,tx:20,t:1}};
 window.rpc={declare:x=>async()=>data[x.method]||{}};
 window.view=window.baseclass={extend:x=>x};
 window._=s=>s;window.L={resource:s=>'/'+s,url:x=>'/'+x,hasViewPermission:()=>true,resolveDefault:(v,d)=>Promise.resolve(v).catch(()=>d),bind:(fn,obj,...a)=>fn.bind(obj,...a)};
 window.poll={add(){},remove(){}};
 window.q=new Function(src)();
 window.form={JSONMap:class {section(){return {option(){return {subsection:{option(){return {}}}}}}}render(){return Promise.resolve(E('div',{},'backup'))}}};
 },read('out/p17/q10layout.js'));



 page.setDefaultTimeout(4500);
 page.on('dialog',d=>d.accept());
 await page.evaluate(src=>{
  window.sample='111111111111111';window.base='';window.rpc={declare:o=>async(...args)=>{
   if(o.method==='md_check')return {a:'match',b:'different'};
   if(o.method==='imei_capture')window.base=window.sample;
   return {current:window.sample,original:window.base,saved:window.base?1700000000:0,result:!window.base?'empty':window.base===window.sample?'match':'different'};
  }};
  document.body.replaceChildren(new Function(src)().render());
 },read('out/p20/imei.js'));
 const text=t=>page.getByText(t,{exact:true});
 await text('尚未记录原始 IMEI').waitFor();
 await text('记录原始 IMEI').click();
 await text('当前 IMEI 与原值一致').waitFor();
 if(!await text('记录原始 IMEI').isDisabled())throw Error('overwrite');
 for(const width of [320,375,768,1440]){
  await page.setViewportSize({width,height:850});
  if(!await page.evaluate(()=>{
   const a=[...document.querySelectorAll('button')].map(b=>b.getBoundingClientRect());
   return document.documentElement.scrollWidth<=innerWidth && a.every((r,i)=>r.width>50&&a.every((v,j)=>i===j||v.left>=r.right+6||v.right<=r.left-6||v.top>=r.bottom+6||v.bottom<=r.top-6));
  }))throw Error('overflow/gaps '+width);
 }
 for(const full of [false,true]){
  await page.evaluate(v=>window.sample=v,full?'333333333333333':'222222222222222');
  if(full)await text('显示号码').click();
  const p=page.waitForEvent('download');
  await text('刷新并下载 TXT').click();
  const f=await p,body=read(await f.path());
  if(!body.includes('与原值不同')||!body.includes(full?'333333333333333':'•••••••••••2222')||(!full&&/\d{15}/.test(body)))throw Error('TXT');
  await f.delete();
 }
 await page.evaluate(()=>window.sample='111111111111111');
 await text('核验回滚结果').click();
 await text('当前 IMEI 与原值一致').waitFor();
 if(failures.length)throw Error(failures.join(' '));
 console.log('LAYOUT_320_375_768_1440_OK TXT_REFRESH_MASK_FULL_OK VERIFY_OK');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
