'use strict';'require baseclass';'require fs';'require rpc';'require uci';var callGetUnixtime=rpc.declare({object:'luci',method:'getUnixtime',expect:{result:0}});var callLuciVersion=rpc.declare({object:'luci',method:'getVersion'});var getBuild=rpc.declare({object:'q10',method:'build',expect:{}});
var readBench=rpc.declare({object:'q10',method:'bench',expect:{}});

// Cache immutable metadata for this view. Retry an unavailable service.
function metadata(request,key){
 let cached,until=0;
 return function(){
  if(cached && Date.now()<until)return Promise.resolve(cached);
  return request().then(value=>{
   if(value && value[key]){cached=value;until=Date.now()+60000}
   return value;
  });
 };
}
callLuciVersion=metadata(callLuciVersion,'revision');
getBuild=metadata(getBuild,'kernel_lab');
readBench=metadata(readBench,'score');
var callQ10CPU=rpc.declare({object:'q10',method:'cpu',expect:{}});var callSystemBoard=rpc.declare({object:'system',method:'board'});var callSystemInfo=rpc.declare({object:'system',method:'info'});callSystemBoard=metadata(callSystemBoard,'kernel');
return baseclass.extend({title:_('System'),load:function(){return Promise.all([L.resolveDefault(callSystemBoard(),{}),L.resolveDefault(callSystemInfo(),{}),L.resolveDefault(callLuciVersion(),{revision:_('unknown version'),branch:'LuCI'}),L.resolveDefault(callGetUnixtime(),0),uci.load('system'),L.resolveDefault(callQ10CPU(),{}),L.resolveDefault(readBench(),{}),L.resolveDefault(getBuild(),{})]);},render:function(data){var boardinfo=data[0],systeminfo=data[1],luciversion=data[2],unixtime=data[3],cpu=data[5]||{};luciversion=luciversion.branch+' '+luciversion.revision;var datestr=null;if(unixtime){var date=new Date(unixtime*1000),zn=uci.get('system','@system[0]','zonename')?.replaceAll(' ','_')||'UTC',ts=uci.get('system','@system[0]','clock_timestyle')||0,hc=uci.get('system','@system[0]','clock_hourcycle')||0;datestr=new Intl.DateTimeFormat(undefined,{dateStyle:'medium',timeStyle:(ts==0)?'long':'full',hourCycle:(hc==0)?undefined:hc,timeZone:zn}).format(date);}
var build=data[7]||{},kernel=boardinfo.kernel||'—';
if(build.kernel_lab)kernel+='-'+build.kernel_lab;
if(build.system_lab&&build.kernel_lab!==build.system_lab)kernel+='（系统 '+build.system_lab+'）';
const result=data[6]||{};
const reason={timeout:'超时',threads:'线程数异常',crc:'校验数据不全',validation:'结果校验异常',duration:'时长不足',score:'分数解析异常',storage:'缓存写入异常',exec:'程序退出异常',dvfs:'调频状态变化'}[result.reason];
const score=result.state==='done' && result.threads===4 && Number.isFinite(result.score) && result.score>0
 ? Math.round(result.score) : result.state==='paused'?'等待调频恢复':result.state==='interrupted'?'上次测试中断':result.state==='failed'?(reason||'测试失败'):result.state==='running'?'测试中':result.state==='pending'?'等待空闲':'—';
const model=(cpu.model||'MediaTek MT6890')+' （cpumark：'+score+'）';
var fields=[_('Hostname'),uci.get('system','@system[0]','pretty_hostname')||boardinfo.hostname,_('Model'),boardinfo.model,'处理器型号',model,'CPU 温度',typeof cpu.temperature_c==='number'?cpu.temperature_c.toFixed(1)+' ℃':'未取得读数',_('Architecture'),boardinfo.system,_('Target Platform'),(L.isObject(boardinfo.release)?boardinfo.release.target:''),_('Firmware Version'),(L.isObject(boardinfo.release)?boardinfo.release.description+' / ':'')+(luciversion||''),_('Kernel Version'),kernel,_('Local Time'),datestr,_('Uptime'),systeminfo.uptime?'%t'.format(systeminfo.uptime):null,_('Load Average'),Array.isArray(systeminfo.load)?'%.2f, %.2f, %.2f'.format(systeminfo.load[0]/65535.0,systeminfo.load[1]/65535.0,systeminfo.load[2]/65535.0):null];if(cpu.current_mhz)fields.splice(8,0,'CPU 实测频率',cpu.current_mhz.toFixed(0)+' MHz');
var modes={waiting:'等待启动',starting:'校验中',disabled:'已手动关闭',recovery:'上次启动校验中断，已暂停',firmware:'MCUPM 固件不匹配',platform:'核心未就绪',sensor:'温度读数无效',warm:'启动温度过高',clock:'初始频率未通过校验',occupied:'已有调频驱动',guard:'无法更新启动保护标记',failed:'调频停止，请检查日志并重启'};
if(cpu.dvfs){
 var label=modes[cpu.dvfs]||'状态未知';
 if(cpu.dvfs==='active'){
  label=cpu.governor==='schedutil'?'自动 · schedutil':cpu.governor||'已启用';
  if(cpu.minimum_khz>0&&cpu.maximum_khz>=cpu.minimum_khz)label+=' · '+Math.round(cpu.minimum_khz/1000)+'–'+Math.round(cpu.maximum_khz/1000)+' MHz';
 }else if(cpu.dvfs_error)label+=' ('+cpu.dvfs_error+')';
 fields.splice(cpu.current_mhz?10:8,0,'CPU 调频',label);
}
var table=E('table',{'class':'table'});for(var i=0;i<fields.length;i+=2){table.appendChild(E('tr',{'class':'tr'},[E('td',{'class':'td left','width':'33%'},[fields[i]]),E('td',{'class':'td left'},[(fields[i+1]!=null)?fields[i+1]:'?'])]));}
return table;}});