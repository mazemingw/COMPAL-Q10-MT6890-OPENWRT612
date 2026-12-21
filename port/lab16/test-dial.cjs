const {chromium}=require(process.cwd()+'/out/p17/test/node_modules/playwright-core');
const fs=require('fs'),assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']});
 try{
 const page=await browser.newPage({viewport:{width:365,height:780}});
 let errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>r.fulfill({contentType:'text/html',body:'<!DOCTYPE html><body></body>'}));
 await page.goto('https://q10.test/');
 const src=fs.readFileSync('out/lab16/dial.js','utf8');
 assert.equal(src,fs.readFileSync('port/lab16/dial.js','utf8'));
 await page.evaluate(src=>{
  window.events=[];window.current={};
  const orig=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  navigator.mediaDevices.getUserMedia=async opts=>{const stream=await orig(opts);window.track=stream.getTracks()[0];return stream};
  function E(tag,attrs={},children=[]){
   const el=document.createElement(tag);for(const [name,val] of Object.entries(attrs))el.setAttribute(name,val);
   el.append(...[].concat(children));return el;
  }
  const rpc={declare:({method})=>async(...args)=>{
   events.push([method,args[0]]);
   if(method==='call_status')return args[0]==='radio'?new Promise(()=>{}):{...current};
   if(method==='hangup')current={};
   if(method==='answer')current={state:0,active:true};
   if(method==='dial')current={state:2};
   return {ok:true};
  }};
  const view=new Function('view','rpc','poll','E',src)({extend:x=>x},rpc,{add:fn=>window.tick=fn},E);
  document.body.append(view.render());
 },src);
 await page.waitForFunction(()=>window.track&&!track.enabled);
 const status=r=>page.evaluate(async r=>{current=r;await tick()},r);
 const inc={state:4,number:'10010',ringing:true};
 await status(inc);
 const dialog=page.locator('dialog[open]');
 await dialog.waitFor({timeout:2000});
 let rect=await dialog.boundingBox();assert.equal(rect.height,780);assert.equal(rect.width,365);
 assert.equal(await dialog.locator('strong').innerText(),'10010');
 assert(!await page.evaluate(()=>events.some(([k])=>k==='voice'||k==='answer')));
 await dialog.getByText('接听',{exact:true}).click();
 await page.waitForFunction(()=>track.enabled);
 await page.locator('#q10-dialer').getByText('静音',{exact:true}).click();
 assert(!await page.evaluate(()=>track.enabled));
 await status({});
 assert(await page.evaluate(()=>track.readyState==='ended'));
 await status(inc);
 await dialog.getByText('拒接',{exact:true}).click();
 await dialog.waitFor({state:'hidden'});
 await page.locator('input').fill('10086');await page.getByText('拨打',{exact:true}).click();
 await page.waitForFunction(()=>current.state===2&&track.readyState==='live'&&!track.enabled);
 await status({state:0,active:true});
 await page.waitForFunction(()=>track.enabled);
 await status({state:0,active:true,ringing:true,incoming_number:'10000',number:'10086'});
 assert.equal(await dialog.locator('strong').innerText(),'10000');
 await dialog.getByText('收起',{exact:true}).click();
 await page.evaluate(()=>window.dispatchEvent(new Event('pagehide')));
 assert(await page.evaluate(()=>track.readyState==='ended'&&events.filter(([k])=>k==='hangup').length===1));
 assert.deepEqual(errors,[]);
 console.log('PASS dial: muted prewarm, slow IMS, fullscreen, answer, mute, release, reject, dial, waiting, pagehide');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
