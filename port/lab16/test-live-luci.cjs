// Read-only page smoke test using a fresh profile, no settings changes or reboot.
const {chromium}=require(process.cwd()+'/out/p17/test/node_modules/playwright-core');
const assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try {
  const origin='https://192.168.77.1';
  const page=await browser.newPage({ignoreHTTPSErrors:true});
  const errors=[];
  page.setDefaultTimeout(10000);
  page.on('pageerror',e=>errors.push(e.name+' '+e.message.slice(0,64)));
  page.on('response',async r=>{
   if(r.request().method()==='POST'){
    try{
     const raw=r.request().postDataJSON(),res=await r.json();
     const arr=Array.isArray(raw)?raw:[raw],rs=Array.isArray(res)?res:[res];
     for(const a of arr){
      if(a.params?.[1]==='uci'&&a.params?.[2]==='get'&&rs.find(x=>x.id===a.id)?.error)console.log('UCI error for',a.params[3]?.config||'unknown');
     }
    }catch{}
   }
   const u=new URL(r.url());
   if(/(q10layout|view\/q10\/overview)\.js$/.test(u.pathname))console.log(r.status(),u.pathname,u.searchParams.get('v')?.slice(-25));
  });
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const url=origin+'/cgi-bin/luci/admin/status/q10';
  await page.goto(url,{waitUntil:'domcontentloaded'});
  if(await page.locator('input[name=luci_password]').count()){
    await page.locator('input[name=luci_username]').fill('root');
    await page.locator('input[name=luci_password]').fill(require('fs').readFileSync(0,'utf8').trim());
    await Promise.all([page.waitForNavigation({waitUntil:'domcontentloaded'}),page.locator('input[name=luci_password]').press('Enter')]);
  }
  if(await page.locator('input[name=luci_password]').count())throw Error('login required');
  if(!page.url().includes('/admin/status/q10'))await page.goto(url,{waitUntil:'domcontentloaded'});
  try{
   await page.locator('.q12 h2').filter({hasText:'基带与USB'}).waitFor({timeout:16000});
   await page.getByText('USB-C 工作模式',{exact:true}).waitFor();
   await page.locator('.q12').getByText(/USB 主机.*未启用|USB 主机总线就绪|USB 主机总线未就绪/).waitFor();
   assert.equal(await page.locator('.q12 button').filter({hasText:'保存模式'}).count(),1);
   assert(!await page.getByText('q is not defined').count());
   console.log('PASS real LuCI page, cellular panel, USB status, save control, current mode',await page.locator('select[aria-label="USB 模式"]').inputValue());
  }finally{console.log('page errors',errors, 'visible errors',await page.locator('.alert-message.error:visible').count())}
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message.split('\n')[0]);process.exitCode=1});
