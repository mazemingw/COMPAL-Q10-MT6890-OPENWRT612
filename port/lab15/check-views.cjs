// Run against the JS files read back from the signed UBI. No device I/O.
const fs=require('fs'), path=require('path'),assert=require('assert/strict');
const dir=path.resolve(__dirname,'../../out/lab15');
const calls=[];
const replies={getUnixtime:1797386355,board:{kernel:'6.12.118-q10-openwrt-nvmex-P20'},build:{system_lab:'Lab15',kernel_lab:'Lab15'},bench:{state:'idle'},bench_run:{state:'running'},status:{usb_mode:'rndis',data_enabled:true,interfaces:{}},ports:{mode:'rndis',saved:'rndis'},power:{available:true,voltage_v:3.75,percent:22,ibus_ua:500000,vbus_uv:5000000,fastcharge_note:'测试中'}};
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
 replies.cpu={model:'MediaTek MT6890 / Cortex-A55 ×4'};
 for (const [state,label] of [['pending','待测'],['running','测试中'],['failed','测试失败'],['done','12346']]) {
  replies.bench={state,threads:4,score:12345.67};
  const sys=await render('10_system');
  assert.match(sys.textContent,/P20-Lab15/);
  assert(sys.textContent.includes(replies.cpu.model+' （cpumark：'+label+'）'));
  assert(!button(sys,'开始测试')&&!sys.textContent.includes('次/秒')&&!sys.textContent.includes('单线程'));
 }
 assert(!calls.includes('bench_run'));
 console.log('PASS CPU label, rounding, pending/running/failed/done, no manual start');
 const base=await render('overview');
 for(let s of ['关闭移动数据','刷新网卡状态','导出 USB 诊断','保存模式'])assert(button(base,s),s);
 assert.match(base.textContent,/USB 网卡接 LAN/);
 await button(base,'关闭移动数据').attr.click();assert(button(base,'开启移动数据'));assert(calls.includes('data_off'));
 await button(base,'开启移动数据').attr.click();assert(button(base,'关闭移动数据'));assert(calls.includes('data_on'));
 replies.status.modem='md1:5';replies.status.md_nr_assert=true;replies.status.md_ccci_assert=true;
 assert.match((await render('overview')).textContent,/基带异常.*NR SLM 8013.*CCCI 2031/);
 console.log('PASS q10/overview: mobile data both ways, USB LAN, refresh, diagnostics');
 const battery=await render('16_q10_battery');assert.match(battery.textContent,/RT9467.*测试中/);
 assert.doesNotMatch(battery.textContent,/NaN|undefined/);
 replies.power.vbus_uv=0;assert.match((await render('16_q10_battery')).textContent,/快充状态/);
 Object.assign(replies.power,{vbus_uv:5030000,ibus_ua:1000000,ref_active:1,ref_te:0,iin_sel:0,ilim_en:0,ocp_high:1,te_en:0,wt_fc:4,mivr_active:1,fastcharge_note:'参考版供电 · 未主动请求 9 V'});
 const ref=await render('16_q10_battery');
 assert.match(ref.textContent,/3.25 A 档.*ILIM 关.*电感过流高档/);
 assert.match(ref.textContent,/充电终止.*关闭.*12 h/);
 assert.match(ref.textContent,/输入电压受限.*无法确认是否装有电池/);
 console.log('PASS reference input ceiling, OCP, TE, timer, MIVR and battery status');
 replies.ports={mode:'host',host_boot:true,otg_state:'on',otg_diag:{pin_available:1,gpio41:1},otg_uv:'5050000',ports:[{bridge:'br-lan',link:'1',speed:1000,name:'eth0',driver:'r8152'}]};
 const ports=await render('29_ports');assert.match(ports.textContent,/已加入 LAN/);
 assert.match(ports.textContent,/正在供电 · 5.05 V/);
 assert.match(ports.textContent,/GPIO41.*高电平/);
 replies.ports.otg_state='gpio-not-high';assert.match((await render('29_ports')).textContent,/GPIO41 高电平确认失败/);
 replies.ports.otg_state='boost-bat-uv';assert.match((await render('29_ports')).textContent,/电池欠压，请先拔下网卡并充电/);
 replies.ports.otg_state='boost-fault'; replies.ports.otg_latched='1';
 assert.match((await render('29_ports')).textContent,/升压保护 · 拔下设备后复位/);
 replies.ports.otg_state='waiting';replies.ports.otg_latched='0';
 replies.ports.otg_diag={trip_reason:'vbus-high',trip_sample_uv:5250000,trip_prev_uv:5050000,trip_uptime_s:47};
 assert.match((await render('29_ports')).textContent,/输出电压过高 · 开机后 47 秒 · 采样 5.250 V · 上次有效值 5.050 V/);
 replies.ports.otg_diag={trip_reason:'adc-error',trip_adc_raw:-110,trip_sample_uv:-1,trip_uptime_s:48};
 assert.match((await render('29_ports')).textContent,/VBUS 采样失败 · 开机后 48 秒 · ADC 错误 -110/);
 await button(base,'刷新网卡状态').attr.click();assert.match(base.textContent,/ADC 错误 -110/);
 console.log('PASS battery, port bridge, OTG output and fault');
 replies.build.kernel_lab='Lab7';assert.match((await render('10_system')).textContent,/P20-Lab7（系统 Lab15）/);
 console.log('PASS mixed-version display');
})().catch(e=>{console.error(e);process.exitCode=1});
