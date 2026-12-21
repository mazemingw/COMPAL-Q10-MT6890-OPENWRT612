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

 page.setDefaultTimeout(4000);
 for (const fail of [true,false]){
 await page.evaluate(async({src,fail})=>{
 window.ui={awaitReconnect(){}};
 window.confirm=()=>true;
 window.fs={exec:async(p,a)=> fail?{code:1,stderr:'预检拒绝'}:{code:0,stdout:a[0]==='apply'?'QUEUED':'WRITING'}};
 let v=new Function(src.replace("reset();input.onchange=reset;", "reset();input.onchange=reset;digest='abc';ver='P19';apply.disabled=false;"))();
 document.body.replaceChildren(await v.render([{},'q','','','']));
 },{src:read('out/p18/flash.js'),fail});
 await page.getByText('升级并重启',{exact:true}).click();
 const box=page.locator('#q18-update');
 await box.getByText(fail?'升级未启动':'正在刷写固件',{exact:true}).waitFor();
 if(fail){await box.getByText('返回检查').click();continue;}
 if(!await box.evaluate(e=>e.open&&e.scrollWidth<=e.clientWidth&&getComputedStyle(e.querySelector('.q18-spin')).animationName==='q18turn'))throw Error('spinner');
 console.log('UPGRADE_UI_OK');
 }
 await page.evaluate(async src=>{
 let sa={act:11,nr:1,eps:0,ims:1},lte={act:7,nr:0,eps:1,ims:1};
 let list=[{bearer:sa},{state:2,bearer:sa},{state:0,active:true,bearer:lte},{bearer:lte},{bearer:sa}];
 window.rpc={declare:x=>async()=>x.method==='call_status'?list.shift():{}};
 window.poll={add:fn=>window.sample=fn};
 document.body.replaceChildren(new Function(src)().render());
 },read('out/p18/dial.js'));
 for(let i=0;i<4;i++)await page.evaluate(()=>window.sample());
 await page.getByText('现已回到 5G SA',{exact:false}).waitFor();
 console.log('CALL_UI_OK');
 if(failures.length)throw Error(failures.join(' '));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
