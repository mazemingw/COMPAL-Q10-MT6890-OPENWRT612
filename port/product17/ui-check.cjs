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
 for(let n of ['flash','power','bands','air6']){
 const script=read(n==='flash'?'out/p17/flash.js':'port/product17/'+n+'.js');
 await page.evaluate(async({script,n})=>{
 const v=new Function(script)(), args={flash:[{},'q','','',''],power:{mode:'direct',low:50,high:80},bands:[{rat:{mode:'auto',raw:'21'},supported:{nr:[41,78],lte:[3]},current:{nr:[41],lte:[3]}},{primary:{pci:783,band:41,rat:'NR',frequency_mhz:2524.95000001}}]};
 document.body.replaceChildren(await v.render(args[n]));
 },{script,n});
 if(n==='air6')await page.frameLocator('iframe').getByText('2524.95 MHz',{exact:false}).first().waitFor({timeout:5000});
 const f=n==='air6'?page.frames()[1]:page;
 const [width,sw,txt]=await f.evaluate(()=>[innerWidth,document.body.scrollWidth,document.body.innerText]);
 console.log(n,width,sw,txt.substring(0,55));
 if(sw>width+1)failures.push(n+' overflow');
 if(n==='flash'&&(!txt.includes('上传并校验')||txt.includes('sysupgrade-compatible')))failures.push('upgrade');
 if(n==='air6'){await page.screenshot({path:'out/p17/air6-small.png',fullPage:true});await page.setViewportSize({width:1160,height:860});await page.waitForTimeout(400);await page.screenshot({path:'out/p17/air6-wide.png'});}
 }
 if(failures.length)throw Error(failures.join());
 }finally{await browser.close()}
})();
