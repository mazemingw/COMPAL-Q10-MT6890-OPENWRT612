'use strict';
'require view';
'require rpc';
'require poll';
const run=rpc.declare({object:'q10',method:'taier_start',params:['city','isp','mode','family'],expect:{}});
const read=rpc.declare({object:'q10',method:'taier_status',expect:{}});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  function select(title,items){
   const field=E('select',{'class':'cbi-input-select'},items.map(x=>E('option',{value:x[0]},[x[1]])));
   return [field,E('label',{style:'display:grid;gap:6px'},[title,field])];
  }
  const [city,c]=select('城市','北京 上海 广州 武汉 成都 杭州 重庆 南京 西安 天津 石家庄 太原 呼和浩特 沈阳 长春 哈尔滨 合肥 福州 南昌 济南 郑州 长沙 南宁 海口 贵阳 昆明 拉萨 兰州 西宁 银川 乌鲁木齐'.split(' ').map(x=>[x,x]));
  const [isp,i]=select('运营商',['电信','联通','移动'].map(x=>[x,x]));
  const [mode,m]=select('测试方式',[['single','单线程'],['multi','多线程'],['both','单线程与多线程']]);
  const [family,f]=select('网络协议',[['v4','IPv4'],['v6','IPv6'],['both','双栈']]);
  const info=E('p',{role:'status'}),out=E('div',{style:'overflow:auto'});
  const start=E('button',{type:'button','class':'btn cbi-button cbi-button-apply'},['开始测速']);
  let busy=false,wait=false;
  function draw(v){
   wait=v.state==='running';
   start.disabled=wait;
   info.textContent=({idle:'尚未测速',running:'正在测速，最长约两分钟。',done:'上次测试结果',failed:'未能完成。请检查联网状态或更换节点。'})[v.state]||'状态暂不可用';
   out.replaceChildren();
   if(v.state!=='done'||!Array.isArray(v.rows))return;
   const columns=[['region','节点'],['family','网络'],['rtt','延迟'],['single_down','单线下载'],['single_up','单线上传'],['multi_down','多线下载'],['multi_up','多线上传']];
   out.appendChild(E('table',{'class':'table'},[E('tr',{},columns.map(x=>E('th',{},[x[1]]))),...v.rows.map(row=>E('tr',{},columns.map(x=>E('td',{},[String(row[x[0]]||'—')]))))]));
  }
  async function update(){if(busy)return;busy=true;try{draw(await read())}catch(e){info.textContent='状态读取失败，稍后重试';wait=true}finally{busy=false}}
  start.addEventListener('click',async()=>{
   if(busy||wait||!window.confirm('将使用 Q10 当前出口收发测速流量，可能消耗大量套餐流量。继续吗？'))return;
   start.disabled=busy=true;
   try{draw(await run(city.value,isp.value,mode.value,family.value))}catch(e){wait=true;info.textContent='等待确认任务状态'}finally{busy=false}
  });
  update();poll.add(()=>wait?update():undefined,3);
  return E('div',{},[E('h2',{},['泰尔测速']),E('div',{'class':'cbi-section'},[
   E('p',{},['从 Q10 本机测试当前网络出口。每个方向 5 秒，结果只保存在设备内存，不上传报告。']),
   E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px;margin:18px 0'},[c,i,m,f]),
   start,info,out,E('p',{},['TaierSpeedtest v1.1.0 · ',E('a',{href:'https://github.com/MiaM1ku/taierspeedtest',target:'_blank',rel:'noopener noreferrer'},['项目主页'])])])]);
 }
});
