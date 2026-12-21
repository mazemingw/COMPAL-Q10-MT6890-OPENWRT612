const {chromium}=require(process.env.USERPROFILE+'/Desktop/node-screenshot-test/node_modules/playwright-core');
const assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
(async()=>{
 const b=await chromium.launch({headless:true});try{
 const p=await b.newPage({reducedMotion:'reduce',viewport:{width:860,height:670}});
 await p.setContent('<meta charset="utf-8"><style>body{background:#101010;font:15px Arial}</style>');
 await p.evaluate(src=>{
 const E=(tag,a={},children=[])=>{const dom=document.createElement(tag);for(let k in a)dom.setAttribute(k,a[k]);dom.append(...children);return dom};
 window.sent=[];window.statusV={state:'idle'};window.confirm=window.alert=()=>{throw Error('dialog')};
 const rpc={declare:({method})=>async(...args)=>{if(method==='taier_status')return statusV;sent.push(args);return {state:'running',phase:'locate'}}};
 const poll={add:f=>window.refresh=f};
 const ui=Function('view','rpc','poll','E',src)({extend:x=>x},rpc,poll,E);
 document.body.append(ui.render());
 },fs.readFileSync(path.join(__dirname,'taier.js'),'utf8'));
 const clk=()=>p.locator('.ts-go').click();
 await clk();assert.equal(await p.evaluate(()=>sent.length),1);
 assert(await p.locator('.ts-go').isDisabled());
 assert.deepEqual(await p.evaluate(()=>sent),[['auto','auto','multi','v4']]);
 await p.evaluate(async()=>{
 window.row={registered:'广电',region:'南宁移动',family:'IPv4',network:'cross',rtt:'32ms'};
 statusV={state:'running',rows:[row],mode:'multi',phase:'down',samples:[12.7,82.9,166.12,381.90]};await refresh();
 });
 assert.equal(await p.innerText('.ts-big'),'381.90');
 await p.locator('.ts33').screenshot({path:'desktop.png'});
 await p.setViewportSize({width:370,height:640});
 await p.evaluate(async()=>{statusV={state:'done',rows:[{...row,multi_up:'51.58Mbps',multi_down:'387.49Mbps'}]};await refresh()});
 await p.locator('.ts33').screenshot({path:'mobile.png'});
 await p.click('.ts-settings');await p.selectOption('select >> nth=0','南宁');await p.selectOption('select >> nth=1','联通');
 await p.selectOption('select >> nth=2','both');await p.selectOption('select >> nth=3','both');await clk();
 assert.deepEqual(await p.evaluate(()=>sent[1]),['南宁','联通','both','both']);
 await p.evaluate(async()=>{statusV={state:'done',rows:[{...row,multi_up:'45.58Mbps',multi_down:'331.12Mbps',single_up:'10Mbps',single_down:'30Mbps'},{...row,family:'IPv6',reason:'node'}]};await refresh()});
 await p.locator('.ts-extra button').nth(1).click();assert.equal(await p.innerText('.ts-big'),'331.12');
 await p.locator('.ts-extra button').last().click();assert.match(await p.innerText('.ts-note'),/节点/);
 assert(!await p.evaluate(()=>document.body.scrollWidth>innerWidth));console.log('PASS no dialog, automatic and manual selections, live data, mobile layout, dual stack partial results')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});