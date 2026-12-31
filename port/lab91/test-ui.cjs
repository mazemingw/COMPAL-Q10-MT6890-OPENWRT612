const assert = require('node:assert/strict');
const fs = require('node:fs');
const source = fs.readFileSync(process.argv[2]+'/www/luci-static/resources/view/q10/overview.js', 'utf8');
const E = (tag, attrs = {}, children = []) => ({
  tag, attrs, style:{setProperty(){}}, children: [].concat(children), value: attrs.value || '',
  replaceChildren(...xs) { this.children = xs; },
  get textContent() { return this.children.map(x => x.textContent ?? x).join(' '); },
  set textContent(x) { this.children = [x]; },
  all() { return [this, ...this.children.flatMap(x => x.all ? x.all() : [])]; },
  click() { return this.attrs.click?.(); }, remove() {}
});
let status, lastSave, modal, dialog, download;
const polls = {};
const q = {
  btn: (title, click) => E('button', {click}, title),
  page: (title, items) => E('main', {}, items),
  panel: (title, items, extra) => E('section', {}, items.concat(extra || [])),
  note: s => E('p', {}, s || ''), tools: xs => E('div', {}, xs)
};
const rpc = {declare: ({method}) => async arg => {
  if (method === 'usb_status' || method === 'ports') return status;
  if (method === 'sim_diag') return {format:'q10-sim-86',current:{uptime_s:2,gpio83:1,eint_loaded:1}};
  if (method === 'usb_mode') { lastSave = arg; return {ok:true}; }
  if (method === 'status') return {usb_mode:'auto', data_enabled:true};
  throw Error(method);
}};
const view = new Function('view','rpc','poll','ui','q','E','L','document','URL','setTimeout',source)(
  {extend:x=>x},rpc,{add:(f,t)=>polls[t]=f},
  {showModal:(title,items)=>{modal=title;dialog=E('div',{},items);},hideModal:()=>{dialog=null;}},q,E,{url:()=>''},
  {createElement:tag=>E(tag),body:{appendChild:a=>download=a.download||a.attrs.download}}, {createObjectURL:()=>''},()=>{}
);
(async () => {
  status={busy:true};
  const root=view.render(await view.load());
  await new Promise(resolve=>setImmediate(resolve));
  const pick=root.all().find(x=>x.tag==='select');
  const btn=name=>root.all().find(x=>x.tag==='button'&&x.textContent===name);
  assert(pick.disabled);
  for(const profile of ['lab37','lab73']){
    status={controller:'profile=p16\ncompat='+profile+'\ndata_host=1\nrole=device\nphase=data',
      role_mode:'auto', mode:'rndis', attached:'2', cc:'1', state:'configured'};
    await polls[5]();
    assert.deepEqual(pick.children.map(x=>x.value),['auto','rndis','ecm','ncm','host']);
    assert.match(root.textContent,/RNDIS 已连接/);
    assert.match(root.textContent,profile==='lab37'?/严禁接电池/:/P16 5V直供电-余量供电/);
    pick.value='host'; await polls[5](); assert.equal(pick.value,'host');
    status={controller:'profile=p16\ncompat='+profile+'\ndata_host=1\nrole=host\nphase=host\nhost_mv=5025',
      mode:'host', attached:'1', cc:'2', host_boot:true, devices:[{id:'0bda:8153',drivers:['r8152'],speed:5000}],
      ports:[{name:'eth0',driver:'r8152',bridge:'br-lan',speed:1000,link:'1'}]};
    await polls[5]();
    assert.match(root.textContent,/外接网卡已加入 LAN/);
    assert.match(root.textContent,/主板不启用 USB 反向供电/);
    assert.doesNotMatch(root.textContent,/仅支持从机|undefined|升压已启用/);
  }
  await btn('保存模式').click(); assert.equal(lastSave,'host'); assert.match(modal,/重启/);
  for(const profile of ['lab37','lab73']){
    status={controller:'profile=p16\ncompat='+profile+'\ndata_host=1\nsink_host=1\nrole=device',
      role_mode:'auto',mode:'rndis',attached:'2'};
    await polls[5]();
    assert.equal(pick.children.at(-1).value,'dock');
    assert.match(root.textContent,/可手动选择/);
    const previous=status.controller;
    status.controller=previous.replace('role=device','role=none\nsupply_ok=1');
    await polls[5](); assert.equal(root.textContent.includes('直供输入已验证 9 V'),profile==='lab37');
    assert(root.textContent.includes(profile==='lab37'?'9V直供电-官方+5.4':'5V直供电-余量供电'));
    status.controller=previous;
    const action=name=>dialog.all().find(x=>x.tag==='button'&&x.textContent===name);
    pick.value='dock';lastSave=null;await btn('保存模式').click();
    assert.match(dialog.textContent,/禁止接电脑/);assert.equal(lastSave,null);
    await action('取消').click();assert.equal(lastSave,null);
    await btn('保存模式').click(); await action('确认并保存').click();
    assert.equal(lastSave,'dock');assert.match(modal,/重启/);
    status.role_mode='dock';status.mode='host';status.host_boot=true;
    status.controller=status.controller.replace('role=device','role=host\nhost_status=sink-host\nhost_mv=5000');
    await polls[5]();assert.match(root.textContent,/受电端/);assert.match(root.textContent,/USB 数据角色 · 主机/);
    assert.match(root.textContent,/未识别到 USB 设备/);
    status.host_boot=false;status.controller=status.controller.replace('role=host','role=none').replace('sink-host','input-range');
    await polls[5]();assert.match(root.textContent,/输入不在/);
    pick.value='auto';await btn('保存模式').click();assert.equal(lastSave,'auto');
  }
  status={controller:'profile=p16\nrole=none\nphase=p16'}; await polls[5]();
  assert(!pick.children.some(x=>x.value==='host'));
  status={controller:'presence=1\nrole=device\nphase=data',mode:'ecm'}; await polls[5]();
  assert(pick.children.some(x=>x.value==='host'));
  assert(!pick.children.some(x=>x.value==='dock'));
  status={controller:'presence=-1\nrole=none\nphase=track'};
  await polls[5]();
  assert.match(root.textContent,/温度未知时不主动请求快充/);
  assert(!pick.children.some(x=>x.value==='host'||x.value==='dock'));
  await btn('SIM 诊断').click();
  assert.match(root.textContent,/GPIO83/);
  await btn('导出 SIM 诊断').click();
  assert.match(download,/^Q10-SIM-Lab91-/);
  status={busy:true,partial:true,port_missing:true,system_lab:'Lab91'};
  await polls[5](); await btn('导出 USB 诊断').click();
  assert.match(download,/^Q10-USB-Lab91-/);
  assert.match(root.textContent,/已导出部分诊断/);
  console.log('PASS USB UI profiles, host LAN, save/reboot, partial diagnostics');
})().catch(e=>{console.error(e);process.exitCode=1;});
