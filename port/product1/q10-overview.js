'use strict';
'require view';
'require rpc';
'require poll';
var getStatus = rpc.declare({ object: 'q10', method: 'status', expect: {} });
var redial = rpc.declare({ object: 'q10', method: 'redial', expect: {} });
var sendAT = rpc.declare({ object: 'q10', method: 'at', params: ['command'], expect: {} });
return view.extend({
 load: function() { return getStatus(); },
 render: function(data) {
  var rows = {}, table = E('table', { 'class': 'table' });
  function update(s) {
   var values = { model: s.model, state: s.state, modem: s.modem, sim: s.sim,
    registration: s.registration, operator: s.operator, signal: s.signal,
    extended_signal: s.extended_signal, timezone: s.timezone,
    clock: s.cpu_pll_hz ? (Number(s.cpu_pll_hz) / 1000000).toFixed(0) + ' MHz（CPU PLL 读数）' : '新内核加载后显示' };
   Object.keys(values).forEach(function(k) { if (rows[k]) rows[k].textContent = values[k] || '等待基带就绪'; });
   if (s.interfaces) Object.keys(s.interfaces).forEach(function(k) {
    var n; try { n = JSON.parse(s.interfaces[k]); } catch(e) { n = {}; }
    var addr = (n['ipv4-address'] || []).map(function(a) { return a.address + '/' + a.mask; })
     .concat((n['ipv6-address'] || []).map(function(a) { return a.address + '/' + a.mask; }));
    if (rows[k]) rows[k].textContent = (n.up ? '已连接' : '未连接') + ' ' + (n.l3_device || n.device || '') + ' ' + addr.join(', ');
   });
  }
  [['model','设备'],['state','服务状态'],['modem','基带状态'],['sim','SIM'],
   ['registration','网络注册'],['operator','运营商'],['signal','CSQ 信号'],['extended_signal','CESQ 信号'],
   ['usb','USB 管理'],['lan','无线局域网'],['cellular','蜂窝 IPv4'],['cellular6','蜂窝 IPv6'],['timezone','系统时间']].forEach(function(r) {
   rows[r[0]] = E('td', { 'style': 'white-space:pre-wrap;word-break:break-all' });
   table.appendChild(E('tr', { 'class': 'tr' }, [E('td', {'class':'td'}, r[1]), rows[r[0]]]));
  });
  var input = E('input', {'type':'text','value':'AT+CSQ','maxlength':256,'style':'width:70%'});
  var output = E('pre', {'style':'white-space:pre-wrap'});
  update(data);
  poll.add(function() { return getStatus().then(update); }, 30);
  return E('div', {}, [E('h2', {}, 'CAT Q10'), table,
   E('p', {}, 'APN 在“网络 → 接口 → cellular”中保存并应用。IPv6 仅在运营商实际分配地址后显示为已连接。'),
   E('button', {'class':'btn cbi-button-action','click':function() { return redial().then(function() { output.textContent = '已请求蜂窝重新拨号'; }); }}, '重新拨号'),
   E('p',{},[E('a',{'href':L.url('admin','services','q10-at')},'打开带预置命令的 AT 工具')]),E('h3', {}, '快速 AT 命令'), input, ' ', E('button', {'class':'btn cbi-button-action','click':function() {
    output.textContent = '正在执行…'; return sendAT(input.value).then(function(r) { output.textContent = r.response || r.error || JSON.stringify(r); });
   }}, '执行'), output]);
 }, handleSaveApply:null, handleSave:null, handleReset:null
});
