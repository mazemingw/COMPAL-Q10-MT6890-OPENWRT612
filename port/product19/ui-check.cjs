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


 page.setDefaultTimeout(3500);
 await page.evaluate(src=>{
  window.rpc={declare:x=>async(...args)=>x.method==='power'?{available:true,percent:85,vbus_uv:9100000,ibat_ua:950000,ibus_ua:800000,vbat_uv:4190000,charging:true,source_type:4}:x.method==='power_set'?{mode:args[0],low:args[1],high:args[2]}:{}};
  document.body.replaceChildren(new Function(src)().render({mode:'normal',low:50,high:90}));
 },read('port/product19/power.js'));
 const sel=page.locator('select');
 const low=page.getByLabel('恢复充电'),high=page.getByLabel('暂停充电');
 for(const m of ['normal','window','direct','normal']){
  await sel.selectOption(m);
  if(await low.isVisible()!==(m!=='normal')||await high.isVisible()!==(m!=='normal'))throw Error('range');
  if(m==='direct')await low.fill('99');
 }
 await page.getByText('保存并应用',{exact:true}).click();
 await page.getByText('已应用普通充电。',{exact:true}).waitFor();
 if(!(await page.locator('body').innerText()).includes('3.98 W'))throw Error('watts');
 new Function(read('out/p19/overview.js'));
 if(failures.length)throw Error(failures.join(' '));
 console.log('P19 NORMAL WINDOW DIRECT NORMAL HIDE_RANGE AND WATTS OK');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
