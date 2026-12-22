// Run against the JS files read back from the signed UBI. No device I/O.
const fs=require('fs'), path=require('path'),assert=require('assert/strict');
const dir=process.env.Q10_VIEW_DIR||path.resolve(__dirname,'../../out/lab42');
const calls=[],limitsSent=[];
const replies={getUnixtime:1797386355,board:{kernel:'6.12.118-q10-openwrt-nvmex-P20'},build:{system_lab:'Lab42',kernel_lab:'Lab42'},bench:{state:'idle'},bench_run:{state:'running'},status:{usb_mode:'rndis',data_enabled:true,interfaces:{}},ports:{mode:'rndis',saved:'rndis'},power:{available:true,voltage_v:3.75,percent:22,ibus_ua:500000,vbus_uv:5000000,fastcharge_note:'测试中'}};
function E(tag,attr={},children=[]){
 let list=[].concat(children);
 return {tag,attr,style:{setProperty(){}},replaceChildren(...els){list.splice(0,list.length,...els)},disabled:false,list,appendChild(c){list.push(c)},get textContent(){return list.map(c=>c?.textContent??c).join(' ')},set textContent(s){list.splice(0,list.length,s)},all(){return [this,...list.flatMap(c=>c?.all?.()||[])]}};
}
let prompt=null,waiting=false;
const mock={E,ui:{showModal:(title,body)=>{prompt=E('section',{},[title,...body]);},hideModal:()=>{prompt=null},awaitReconnect:()=>{waiting=true}},_:s=>s,L:{url:(...s)=>s.join('/'),isObject:x=>x!==null&&typeof x==='object',resolveDefault:(v,d)=>Promise.resolve(v).catch(()=>d)},window:{confirm:()=>true},document:{getElementById:()=>null,head:E('head')},rpc:{declare:({method})=>async(...args)=>{
  calls.push(method);
  if(method==='usb_status')method='ports';
  const mapped={port_summary:'ports',battery_summary:'power'}[method];
  if(mapped){if(replies[mapped]?.hang)return new Promise(()=>{});return {age:0,sample:structuredClone(replies[mapped])};}
  if(replies[method]?.hang)return new Promise(()=>{});if(method==='charge_trial')limitsSent.push(args);
  if(method==='reboot')return 0;
  if(method==='data_off'||method==='data_on'){replies.status.data_enabled=method==='data_on';return {ok:true}}
  return structuredClone(replies[method]||{});
}},poll:{add(){}},baseclass:{extend:o=>o},view:{extend:o=>o},uci:{load:()=>Promise.resolve(),get:()=>null}};
const load=n=>{
 const source=fs.readFileSync(path.join(dir,n+'.js'),'utf8');
 const imports={E:mock.E,L:mock.L,window:mock.window,document:mock.document,_:mock._};
 let rest=source;
 while(true){
  const d=rest.match(/^\s*['"](?:use strict|require ([\w.]+)(?: as (\w+))?)['"]\s*;/);
  if(!d)break;
  if(d[1]){const id=d[2]||d[1];imports[id]=mock[id];}
  rest=rest.slice(d[0].length);
 }
 assert(!/['"]require [\w.]+(?: as \w+)?['"];/.test(rest),n+': dependency after executable code');
 return new Function(...Object.keys(imports),source)(...Object.values(imports));
};
const button=(t,s)=>t.all().find(x=>x.tag==='button'&&x.textContent===s);
async function render(n){const v=load(n);return await v.render(await v.load())}
(async()=>{
 mock.summary=load('q10summary');
 mock.q=load('q10layout');
 replies.cpu={model:'MediaTek MT6890 / Cortex-A55 ×4'};
 for (const [state,label] of [['paused','等待调频恢复'],['interrupted','上次测试中断'],['pending','等待空闲'],['running','测试中'],['failed','测试失败'],['done','12346']]) {
  replies.bench={state,threads:4,score:12345.67};
  const sys=await render('10_system');
  assert.match(sys.textContent,/P20-Lab42/);
  assert(sys.textContent.includes(replies.cpu.model+' （cpumark：'+label+'）'));
  assert(!button(sys,'开始测试')&&!sys.textContent.includes('次/秒')&&!sys.textContent.includes('单线程'));
 }
 assert.doesNotMatch((await render('10_system')).textContent,/CPU 实测频率/);
 replies.cpu.current_mhz=997.605;
 assert.match((await render('10_system')).textContent,/CPU 实测频率.*998 MHz/);
 replies.cpu.dvfs='active';replies.cpu.governor='schedutil';replies.cpu.minimum_khz=500000;replies.cpu.maximum_khz=2000000;
 assert.match((await render('10_system')).textContent,/998 MHz.*CPU 调频.*自动 · schedutil · 500–2000 MHz/);
 replies.cpu.maximum_khz=1060000;
 assert.match((await render('10_system')).textContent,/500–1060 MHz/);
 delete replies.cpu.current_mhz;
 replies.cpu.dvfs='recovery';assert.match((await render('10_system')).textContent,/CPU 调频.*校验中断/);
 replies.cpu.dvfs='failed';replies.cpu.dvfs_error=-34;
 assert.match((await render('10_system')).textContent,/调频停止.*-34/);
 delete replies.cpu.dvfs;
 assert(!calls.includes('bench_run'));
 console.log('PASS CPU label, rounding, pending/running/failed/done, no manual start');
 const base=await render('overview');
 for(const [controller,extra,want] of [
  ['role=none\nphase=bc12',{},'正在识别数据口或充电器'],
  ['role=none\nphase=track\nverified=1',{mode:'rndis'},'快充已验证'],
  ['role=device\nphase=data',{mode:'rndis',state:'configured'},'RNDIS 已连接'],
  ['role=device\nphase=data',{mode:'ecm',state:'not attached'},'ECM 等待对端识别'],
  ['role=host\nphase=host',{host_boot:true,mode:'host',ports:[{bridge:'br-lan'}]},'外接网卡已加入 LAN'],
  ['profile=p16\nrole=device',{},'P16 直供电版仅支持从机']
 ]){
  replies.ports={controller,role_mode:'auto',...extra};
  await button(base,'刷新网卡状态').attr.click();
  assert(base.textContent.includes(want),want);
  if(!controller.includes('verified=1'))assert(!base.textContent.includes('快充已验证'));
 }
 replies.ports={mode:'rndis',saved:'rndis'};
 console.log('PASS USB status: detection, verified charge, RNDIS, ECM, LAN and P16');
 for(let s of ['关闭移动数据','刷新网卡状态','导出 USB 诊断','保存模式'])assert(button(base,s),s);
 assert.match(base.textContent,/USB 网卡接 LAN/);assert.match(base.textContent,/自动 · 电脑 RNDIS/);
 await button(base,'关闭移动数据').attr.click();assert(button(base,'开启移动数据'));assert(calls.includes('data_off'));
 await button(base,'开启移动数据').attr.click();assert(button(base,'关闭移动数据'));assert(calls.includes('data_on'));
 replies.status.modem='md1:5';replies.status.md_nr_assert=true;replies.status.md_ccci_assert=true;
 assert.match((await render('overview')).textContent,/基带异常.*NR SLM 8013.*CCCI 2031/);
 console.log('PASS q10/overview: mobile data both ways, USB LAN, refresh, diagnostics');
 const pick=base.all().find(e=>e.tag==='select'&&e.attr['aria-label']==='USB 模式');
 assert.match(base.textContent,/基带与USB/);
 assert.doesNotMatch(base.textContent,/OTG 目标|重启后切换|GPIO41/);
 const saveUSB=()=>button(base,'保存模式').attr.click();
 await saveUSB();assert(!prompt);
 pick.value='host';replies.usb_mode={error:'拒绝'};await saveUSB();assert(!prompt);
 replies.usb_mode={ok:true};await saveUSB();assert(prompt);
 button(prompt,'稍后重启').attr.click();assert(!prompt&&!calls.includes('reboot'));
 pick.value='ncm';await saveUSB();const now=button(prompt,'立即重启');
 await Promise.all([now.attr.click(),now.attr.click()]);assert(waiting&&calls.filter(x=>x==='reboot').length===1);
 console.log('PASS USB unchanged, save error, postpone, single confirmed system.reboot');
 Object.assign(replies.power,{vbat_uv:3750000,temperature_c:26.6,charger_junction_decic:280,ibus_ua:1350000,vbus_uv:8900000,percent:22});
 const battery=await render('16_q10_battery');
 assert.equal(battery.list.length,3);
 Object.assign(replies.power,{time_label:'预计可用',time_text:'约 4 小时'});
 assert.match((await render('16_q10_battery')).textContent,/预计可用.*约 4 小时/);
 replies.power_history={samples:'61,78,2\n40,79,3\n0,72,1\n'};
 assert.match(battery.textContent,/22% · 3.75 V.*8.90 V · 12.02 W.*26.6 ℃ . 28.0 ℃/);
 assert.doesNotMatch(battery.textContent,/NaN|undefined|快充状态|电池侧|供电策略/);
 replies.power.vbus_uv=0;assert.match((await render('16_q10_battery')).textContent,/未接入/);
 Object.assign(replies.power,{vbus_uv:5030000,ibus_ua:1000000,ref_active:1,ref_te:0,iin_sel:0,ilim_en:0,ocp_high:1,te_en:0,wt_fc:4,mivr_active:1,fastcharge_note:'参考版 5 V 供电'});
 const ref=await render('power');
 assert.match(ref.textContent,/3.25 A 档.*ILIM 关.*电感过流高档/);
 assert.match(ref.textContent,/充电终止.*关闭.*12 h/);
 assert.match(ref.textContent,/输入电压受限.*无法确认是否装有电池/);
 Object.assign(replies.power,{charge_trace:'builtin=1\nprobe_done_ms=820\ncontroller_ms=960\nbare_ms=819\nprobe_presence=0\nprobe_rc=0\nprobe_ms=450\nbc12_ms=1720\nrequest_ms=4190\nverified_ms=6750\npresence=0\nphase=track\nrole=none\nbare_power=1\nraw=4\nrechecks=1\nlast_drop=none\nadc_retries=0\ndrops=0',board_mode:1});
 const bare=await render('power');
 assert.match(bare.textContent,/内核接管.*0[.]45 s.*1[.]72 s/);
 assert.match(bare.textContent,/首次快充请求.*4[.]19 s.*6[.]75 s/);
 assert.match(bare.textContent,/单板供电初始化.*0[.]82 s.*内核探测阶段/);
 console.log('PASS early boot milestones');
 assert.match(bare.textContent,/无电池 · 单板供电/);
 assert.doesNotMatch(bare.textContent,/无法确认是否装有电池|电池电量 \/ 电压/);
 Object.assign(replies.power,{charge_trace:'',board_mode:0});
 for(const available of [true,false]){
  replies.power.available=available;
  const power=await render('power');
  assert(button(power,'单板重新检测')&&button(power,'重新协商 9 V'));
  assert(power.textContent.indexOf('单板重新检测')<power.textContent.indexOf('实时供电'));
  await button(power,'开始 120 秒实验').attr.click();assert.equal(limitsSent.length,0);
 }
 Object.assign(replies.power,{available:true,vbus_uv:9100000,ntc_mc:26000,limits_active:1,fast_verified:1,fastcharging:true,adc_error:0,iaicr_ma:1500,ichg_ma:2000,target_in_ma:1500,target_bat_ma:2000});
 const ready=await render('power');
 const num=label=>ready.all().find(e=>e.attr?.['aria-label']===label);
 num('USB 输入上限 (A)').value='3.00';num('电池充电上限 (A)').value='5.1';
 await button(ready,'开始 120 秒实验').attr.click();assert.equal(limitsSent.length,0);
 num('电池充电上限 (A)').value='5';
 await button(ready,'开始 120 秒实验').attr.click();await button(ready,'停止并恢复默认').attr.click();
 assert.deepEqual(limitsSent,[[3000,5000],[0,0]]);
 console.log('PASS both 9V controls, input validation, 5A request and stop');
 console.log('PASS three overview rows and power management diagnostics');
 replies.ports={mode:'host',host_boot:true,otg_state:'on',otg_diag:{control:'opa_mode',ctrl:17,limit:90,cv:103,target_uv:5050000},vbus:'0',ports:[{bridge:'br-lan',link:'1',speed:1000,name:'eth0',driver:'r8152'}]};
 const ports=await render('29_ports');assert.match(ports.textContent,/已加入 LAN/);
 assert.match(ports.textContent,/升压已启用/);
 assert.doesNotMatch(ports.textContent,/GPIO41|5[.]05 V|0[.]00 V|NaN/);
 await button(base,'刷新网卡状态').attr.click();assert.match(base.textContent,/升压已启用/);
 assert.doesNotMatch(base.textContent,/GPIO41|5[.]05 V|0[.]00 V|NaN/);
 replies.ports.otg_state='boost-off';assert.match((await render('29_ports')).textContent,/升压已关闭/);
 replies.ports.otg_state='waiting';assert.match((await render('29_ports')).textContent,/等待网卡/);
 console.log('PASS battery, port bridge, OTG output and fault');
 replies.build.kernel_lab='Lab7';assert.match((await render('10_system')).textContent,/P20-Lab7（系统 Lab42）/);
 console.log('PASS mixed-version display');
 replies.bench={state:'failed',reason:'timeout'};
 assert.match((await render('10_system')).textContent,/cpumark：超时/);
 replies.ports={busy:true};
 await button(base,'刷新网卡状态').attr.click();
 assert.match(base.textContent,/USB 状态读取中/);
 replies.ports=replies.power={hang:true};
 const alarm=setTimeout(()=>{throw Error('blocked overview')},4000);
 const limited=await Promise.all(['16_q10_battery','29_ports'].map(render));
 clearTimeout(alarm);
 for(const item of limited)assert.match(item.textContent,/状态暂不可用/);
 console.log('PASS stalled power and ports');

})().catch(e=>{console.error(e);process.exitCode=1});
