'use strict';
'require view';
'require form';
'require ui';
'require q10layout as q';

return view.extend({
 render:function(){
  var m=this.map=new form.Map('network','APN 设置','可选择运营商预设，也可手填专用 APN。保存并应用后，请到基带状态页重新拨号。');
  var s=m.section(form.NamedSection,'cellular','interface','蜂窝数据连接');
  s.addremove=false;
  var presets=[['cmnet','中国移动'],['3gnet','中国联通'],['ctnet','中国电信'],['cbnet','中国广电']];
  var auto=s.option(form.Flag,'simauto','自动跟随 SIM','启用后根据国内 SIM 选择 APN，手填专用 APN 时请关闭。');
  auto.default='0';auto.rmempty=false;
  var ao=s.option(form.Value,'apn','APN');
  ao.rmempty=false;ao.datatype='and(minlength(1),maxlength(100))';
  var ip=s.option(form.ListValue,'iptype','PDP 类型');
  ip.value('3','IPv4 / IPv6');ip.value('1','IPv4');ip.value('2','IPv6');ip.default='3';
  var auth=s.option(form.ListValue,'auth','认证');
  [['0','无'],['1','PAP'],['2','CHAP'],['3','PAP / CHAP']].forEach(function(p){auth.value(p[0],p[1]);});
  auth.default='0';
  var user=s.option(form.Value,'username','用户名'),pass=s.option(form.Value,'password','密码');
  pass.password=true;
  var original=ao.renderWidget;
  ao.renderWidget=function(section,index,cfg){
   var field=original.call(this,section,index,cfg),input=field.querySelector('input');
   var picker=E('select',{'aria-label':'运营商预设'},[E('option',{value:''},['自定义 APN'])].concat(
    presets.map(function(p){return E('option',{value:p[0]},[p[1]+' · '+p[0]]);})
   ));
   picker.disabled=input.disabled;input.placeholder='手填 APN';
   function manual(){var w=auto.getUIElement(section);if(w)w.setValue('0');}
   input.addEventListener('input',manual);
   function sync(){picker.value=presets.some(function(p){return p[0]===input.value;})?input.value:'';}
   sync();input.addEventListener('input',sync);
   picker.addEventListener('change',function(){
    manual();var apn=picker.value;
    if(!apn){input.focus();input.select();return;}
    [ao,user,pass].forEach(function(o){
     var widget=o.getUIElement(section);
     if(widget)widget.setValue(apn);
    });
    input.dispatchEvent(new Event('change',{bubbles:true}));
   });
   return E('div',{class:'q-preset'},[picker,field]);
  };
  return m.render().then(function(node){
   return q.page(null,[node,q.note('选择预设会同时填入用户名和密码，仍可单独修改。'),
    q.tools([E('a',{class:'q-action',href:L.url('admin','status','q10')},['打开基带状态页'])])]);
  });
 },
 addFooter:function(){
  var self=this;
  function action(label,fn,primary){
   var button=q.btn(label,ui.createHandlerFn(self,fn),primary);
   button.disabled=!!self.map.readonly;
   return button;
  }
  return E('div',{class:'q12'},q.tools([
   action('保存并应用',function(ev){return self.handleSaveApply(ev,'0');},true),
   action('保存',function(ev){return self.handleSave(ev);}),
   action('重置',function(ev){return self.handleReset(ev);}),
   action('强制应用',function(ev){
    if(window.confirm('强制应用将跳过自动回滚，可能导致断网。确认继续？'))return self.handleSaveApply(ev,'1');
   })
  ]));
 }
});
