// Run against the JS files read back from the signed UBI. No device I/O.
const fs=require('fs'), path=require('path'),assert=require('assert/strict');
const dir=path.resolve(__dirname,'../../out/lab9');
const calls=[];
const replies={getUnixtime:1797386355,board:{kernel:'6.12.118-q10-openwrt-nvmex-P20'},build:{system_lab:'Lab9',kernel_lab:'Lab9'},bench:{state:'idle'},bench_run:{state:'running'},status:{usb_mode:'rndis',data_enabled:true,interfaces:{}},ports:{mode:'rndis',saved:'rndis'},power:{available:true,voltage_v:3.75,vbus_uv:5000000,fastcharge_note:'测试中'}};
function E(tag,attr={},children=[]){
 let list=[].concat(children);
 return {tag,attr,disabled:false,list,appendChild(c){list.push(c)},get textContent(){return list.map(c=>c?.textContent??c).join(' ')},set textContent(s){list.splice(0,list.length,s)},all(){return [this,...list.flatMap(c=>c?.all?.()||[])]}};
}
const mock={E,_:s=>s,L:{url:(...s)=>s.join('/'),isObject:x=>x!==null&&typeof x==='object',resolveDefault:(v,d)=>Promise.resolve(v).catch(()=>d)},window:{confirm:()=>true},document:{getElementById:()=>null,head:E('head')},rpc:{declare:({method})=>async(...args)=>{
  calls.push(method);
  if(method==='data_off'||method==='data_on'){replies.status.data_enabled=method==='data_on';return {ok:true}}
  return structuredClone(replies[method]||{});
}},poll:{add(){}},baseclass:{extend:o=>o},view:{extend:o=>o},uci:{load:()=>Promise.resolve(),get:()=>null}};
const load=n=>new Function(...Object.keys(mock),fs.readFileSync(path.join(dir,n+'.js'),'utf8'))(...Object.values(mock));
const button=(t,s)=>t.all().find(x=>x.tag==='button'&&x.textContent===s);
async function render(n){const v=load(n);return await v.render(await v.load())}
(async()=>{
 mock.q=load('q10layout');
 const sys=await render('10_system');
 assert.match(sys.textContent,/CoreMark 1.0/);assert.match(sys.textContent,/P20-Lab9/);
 let go=button(sys,'开始测试'); assert(go&&!go.disabled);await go.onclick();assert(calls.includes('bench_run'));
 console.log('PASS 10_system: CoreMark button, bench_run, P20-Lab9');
 const base=await render('overview');
 for(let s of ['关闭移动数据','刷新网卡状态','导出 USB 诊断','保存模式'])assert(button(base,s),s);
 assert.match(base.textContent,/USB 网卡接 LAN/);
 await button(base,'关闭移动数据').attr.click();assert(button(base,'开启移动数据'));assert(calls.includes('data_off'));
 await button(base,'开启移动数据').attr.click();assert(button(base,'关闭移动数据'));assert(calls.includes('data_on'));
 console.log('PASS q10/overview: mobile data both ways, USB LAN, refresh, diagnostics');
 const battery=await render('16_q10_battery');assert.match(battery.textContent,/快充状态/);
 replies.ports={mode:'host',host_boot:true,ports:[{bridge:'br-lan',link:'1',speed:1000,name:'eth0',driver:'r8152'}]};
 const ports=await render('29_ports');assert.match(ports.textContent,/已加入 LAN/);
 console.log('PASS battery, port bridge');
 replies.build.kernel_lab='Lab7';assert.match((await render('10_system')).textContent,/P20-Lab7（系统 Lab9）/);
 console.log('PASS mixed-version display');
})().catch(e=>{console.error(e);process.exitCode=1});
