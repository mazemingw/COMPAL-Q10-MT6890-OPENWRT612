// Q10 adaptation of inotdream/rg620t-air6-webui, pinned in build-air6.py.
import React,{useState,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {Button, Tag,Space} from '@douyinfe/semi-ui';
import {IconSignal,IconArrowDown,IconArrowUp} from '@douyinfe/semi-icons';
import {Metric,PageCard,SectionHeader,Kv} from './ui/widgets';
import {QualityBar,RingGauge,Sparkline} from './ui/charts';
import '../node_modules/@douyinfe/semi-ui/dist/css/semi.min.css';
import './styles/index.css';
if(location.hash==='#dark')document.body.setAttribute('theme-mode','dark');
const fmt=(n:any,u='')=>Number.isFinite(n)?+n.toFixed(2)+u:'—';
let prev:any=null;
function App(){
 const [state,set]=useState<any>({}), [history,plot]=useState<any[]>([]);
 useEffect(()=>{
  const handler=(e:MessageEvent)=>{
   if(e.origin!==location.origin||e.source!==parent||e.data?.type!=='q10-data')return;
   const {t,radio}=e.data;
   const dt=t.t-prev?.t;
   const valid=dt>0&&dt<30&&prev.dev===t.dev&&t.tx>=prev.tx&&t.rx>=prev.rx;
   const point={rx:valid?(t.rx-prev.rx)*8e-6/dt:null,tx:valid?(t.tx-prev.tx)*8e-6/dt:null,s:radio.rsrp};
   prev=t;set({...e.data,...point});plot(h=>[...h.slice(-59),point]);
  };
  window.addEventListener('message',handler);
  const ro=new ResizeObserver(()=>parent.postMessage({type:'q10-height',h:document.getElementById('root')!.offsetHeight+4},location.origin));
  ro.observe(document.getElementById('root')!);
  return ()=>{window.removeEventListener('message',handler);ro.disconnect()};
 },[]);
 const {radio:r,p,links,tx,rx}=state;
 if(!r)return <div style={{padding:24}}>{parent===window?'请从 LuCI 服务 → Air6 控制台进入':'正在同步 Q10…'}</div>;
 const a=r.carriers?.length?r.carriers:r.primary?[r.primary]:[];
 const label=(c:any)=>(c.rat==='NR'?'n':'B')+(c.band||'—');
 const series=(k:string)=>{const vals=history.map(v=>v[k]).filter(Number.isFinite);return vals.length>=2?vals:[]};
 const grid={display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(min(100%,max(342px,45%)),1fr))',gap:14};
 return <main style={{padding:14,display:'grid',gap:14,minWidth:0}}>
  <style>{'body{min-width:0;min-height:0}main>*{min-width:0}.page-card{min-width:0}.section-header{flex-wrap:wrap} .pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px} a{text-decoration:none}@media(max-width:380px){main{padding:6px!important}.pair{grid-template-columns:1fr}.semi-card-body{padding:12px!important}}'}</style>
  <SectionHeader icon={<IconSignal/>} title="Air6  /  CAT Q10" desc={r.sampled_at?'更新于 '+new Date(r.sampled_at*1000).toLocaleTimeString():r.primary?'实时采样':'等待基带数据'} extra={<Tag color="blue">{r.operator||'未注册'} · {r.technology||'—'}</Tag>}/>
  <Space wrap spacing={10}>{['频段与制式','APN','短信','拨号盘','AT 工具','供电管理','基带状态'].map((name,i)=><Button key={i} theme={i===0?'solid':'light'} onClick={()=>{window.parent.location.href=links[i]}}>{name}</Button>)}</Space>
  <div style={grid}>
  <PageCard title="驻留网络" extra={<Tag>{a.map(label).join(' + ')||'—'}</Tag>}>
    <Kv items={[{label:'服务小区 PCI',value:r.primary?.pci??'—'},{label:'主载波',value:fmt(r.primary?.frequency_mhz,' MHz')},{label:'ARFCN',value:r.primary?.arfcn??'—'},{label:'邻区',value:r.neighbors?.length??'—'}]}/>
    <div style={{marginTop:16,display:'grid',gap:12}}>
    <QualityBar label="RSRP" value={r.rsrp??null} unit="dBm" domain={[-140,-60]}/>
    <QualityBar label="RSRQ" value={r.rsrq??null} unit="dB" domain={[-30,0]}/>
    <QualityBar label="SINR" value={r.sinr??null} unit="dB" domain={[-10,30]}/></div>
  </PageCard>
  <PageCard title="实时吞吐" hint="蜂窝数据 · Mbps">
   <div className="pair"><Metric label="下行" value={fmt(rx)} icon={<IconArrowDown/>} tone="down"/><Metric label="上行" value={fmt(tx)} icon={<IconArrowUp/>} tone="up"/></div>
   <Sparkline series={[{label:'下载',values:series('rx'),tone:'down'},{label:'上传',values:series('tx'),tone:'up'}]} height={130} empty="等待第二次采样"/>
  </PageCard>
  <PageCard title="信号趋势" hint="最近 60 次采样">
   <Sparkline series={[{label:'RSRP · dBm',values:series('s'),tone:'accent'}]} height={108} minRange={10}/>
  </PageCard>
  <PageCard title="电源" extra={<Tag>{p.bypass?'直供':p.charging?'充电中':p.vbus_uv?'已连接':'电池'}</Tag>}>
   <Space wrap spacing={16}><RingGauge percent={p.percent??null} label="估算电量"/>
   <Kv columns={1} items={[{label:'电池',value:fmt(p.voltage_v,' V')},{label:'输入',value:fmt(p.vbus_uv/1e6,' V')},{label:'电池温度',value:fmt(p.temperature_c,' ℃')}]}/></Space>
  </PageCard></div>
  <small>Air6 WebUI · inotdream / Q10 适配 · P17</small>
 </main>
}
createRoot(document.getElementById('root')!).render(<App/>);
