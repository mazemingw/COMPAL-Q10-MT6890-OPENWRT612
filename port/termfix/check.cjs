const {chromium}=require(process.cwd()+'/out/p17/test/node_modules/playwright-core');
(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 for(const proto of ['https','http']){
 const c=await b.newContext({ignoreHTTPSErrors:proto==='https',viewport:{width:1250,height:800}});
 const p=await c.newPage();
 p.on('response',async r=>{
  if(!r.url().includes('/ubus'))return;
  try{
   const a=r.request().postDataJSON(),v=await r.json();
   for(const f of Array.isArray(a)?a:[a]){
    if(f?.params?.[1]==='uci'&&f.params[2]==='get'&&(Array.isArray(v)?v:[v]).some(x=>x.id===f.id&&x.error))
     console.log('uci denied config',f.params[3]?.config);
   }
  }catch{}
 });
 p.setDefaultTimeout(6500);
 p.on('pageerror',e=>console.log('js',e.message.slice(0,115)));
 p.on('response',r=>{if(r.status()>=400)console.log('HTTP',r.status(),new URL(r.url()).pathname.split('/').pop().slice(0,48))});
 const url=proto+'://192.168.77.1/cgi-bin/luci/admin/system/q10-terminal';
 await p.goto(url);
 const pass=p.locator('input[type=password]').first();
 await pass.waitFor();
 console.log(proto,'login required',await p.locator('#q10-console').count()===0);
 await pass.fill(process.env.Q10_TEST_LOGIN);
 await pass.press('Enter');
 const status=p.locator('#q10-term-status');
 try{
 await status.waitFor();
 await p.getByText('开启终端',{exact:true}).click();
 await p.waitForTimeout(700);
 console.log('status',await status.textContent());
 if((await status.textContent()).includes('权限'))throw Error('acl');
 await p.locator('.xterm-rows').filter({hasText:/root@/}).waitFor();
 console.log('connected',new URL(p.url()).protocol,await status.textContent());
 await p.setViewportSize({width:390,height:780});
 await p.waitForTimeout(400);
 await p.locator('.xterm-helper-textarea').focus();
 await p.keyboard.type("printf 'Q10_%s\\n' READY");await p.keyboard.press('Enter');
 await p.locator('.xterm-rows').filter({hasText:/Q10_READY/}).waitFor();
 console.log('interactive OK');
 await p.keyboard.type("sleep 10");await p.keyboard.press('Enter');await p.waitForTimeout(300);
 await p.keyboard.press('Control+c');
 await p.keyboard.type("echo CTRL_''OK");await p.keyboard.press('Enter');
 await p.locator('.xterm-rows').filter({hasText:/CTRL_OK/}).waitFor();
 console.log('interrupt OK');
 await p.getByText('关闭终端',{exact:true}).click();await p.waitForTimeout(400);
 console.log(await status.textContent());
 }catch(e){console.log('test error',e.message.slice(0,180),await status.count()?await status.textContent():'missing');process.exitCode=1;}
 await c.close();
 }
 }finally{await b.close();}
})().catch(e=>{console.error(e.message.slice(0,150));process.exitCode=1})
