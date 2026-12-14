'use strict';
'require network';
'require form';
return network.registerProtocol('q10cell', {
 getI18n: function() { return 'Q10 4G/5G 蜂窝'; },
 getIfname: function() { return this._ubus('l3_device') || this.sid; },
 getPackageName: function() { return null; },
 isFloating: function() { return true; }, isVirtual: function() { return false; },
 getDevices: function() { return null; }, containsDevice: function(ifname) { return network.getIfnameOf(ifname) === this.getIfname(); },
 renderFormOptions: function(s) {
  var o=s.taboption('general',form.DummyValue,'_apn_page','APN 设置');o.rawhtml=true;o.default='<a href="'+L.url('admin','services','q10-apn')+'">服务 → APN 设置</a>';
  o=s.taboption('general',form.ListValue,'iptype','PDP 类型');o.value('3','IPv4 / IPv6');o.value('1','IPv4');o.value('2','IPv6');o.default='3';
  o=s.taboption('general',form.ListValue,'auth','认证');o.value('0','无');o.value('1','PAP');o.value('2','CHAP');o.value('3','PAP / CHAP');o.default='0';
  s.taboption('general',form.Value,'username','用户名');o=s.taboption('general',form.Value,'password','密码');o.password=true;
 }
});
