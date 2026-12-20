'use strict';
'require view';
'require form';
'require fs';
return view.extend({
 render:function() {
  var m=new form.Map('easytier','EasyTier','配置文件采用 EasyTier TOML 格式。填写网络名称、密钥及对端后启用。');
  var s=m.section(form.NamedSection,'main','easytier');
  s.option(form.Flag,'enabled','启用').default='0';
  var o=s.option(form.TextValue,'_config','配置文件');o.rows=22;o.monospace=true;
  o.load=function() { return fs.read('/etc/easytier/config.toml'); };
  o.write=function(section,value) { return fs.write('/etc/easytier/config.toml',value.replace(/\r\n/g,'\n')); };
  return m.render();
 }
});
