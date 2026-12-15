"""Render four Q10 screens against packaged LuCI JS and Design CSS, no device access."""
import json,tempfile,subprocess,re,sys
from pathlib import Path as P
from html import unescape
w=P('out/p12').resolve()
lib=w/'resources'
src=P('port/product1')
def js(n):return (lib/(n+'.js')).read_text('utf8')
scripts={k:js(k) for k in ['ui','form','validation']}
for k in ('sms','bands','overview','apn','q10layout','dial'):
 scripts[k]=(src/(('q10-' if k!='q10layout' else '')+k+'.js')).read_text('utf8')
luci=js('luci').replace('window.LuCI=LuCI;', 'window.LuCI=LuCI;window.testClasses=classes;window.testEnv=env;')
html="""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel=stylesheet href="../p11/design.css"><style>body{margin:0!important;padding:0!important;background:#16191b!important;color:#e5e5e5!important}#maincontent{padding:12px!important;margin:0!important;max-width:100%!important;width:100%!important;box-sizing:border-box}#view{margin:0!important;padding:0!important;}</style></head>
<body class="dark"><div id=maincontent><div id=view></div></div>
<script>window._=s=>s;window.N_=(a,b)=>b;window.windowerror=[];window.onerror=(e,u,n,c)=>{document.title='ERROR '+e+' '+n+' '+c;windowerror.push(e)}</script>
<script>"""+js("cbi")+"""</script>
<script>"""+luci+"""</script>
<script>(function(){const sources="""+json.dumps(scripts,ensure_ascii=False).replace('</','<\\/')+r""";
const env=testEnv;Object.assign(env,{scriptname:'/cgi-bin/luci',requestpath:[],base_url:'resources',resource:'/static',media:'/design',sessionid:'',readonly:false});
const L=window.L=LuCI.prototype,dom=testClasses.dom,E=window.E=dom.create.bind(dom);
L.require=(n)=>Promise.resolve(testClasses[n]);const seen=[];
const cfg={apn:'cbnet',username:'cbnet',password:'cbnet',auth:'0',iptype:'3','.name':'cellular','.type':'interface'};
const uci={loadPackage:async()=>{},load:async()=>{},get:(c,s,k)=>k?cfg[k]:cfg,sections:()=>[cfg],set:()=>{},unset:()=>{},get_first:()=>null};
let ongoing=false,checkDial,stopped=false,toneHz=0;
const rpc={declare:d=>async(...args)=>{seen.push([d.method,args]);return d.method==='dtmf'?{ok:true}:d.method==='call_status'?{active:ongoing,state:ongoing?0:null}:d.method==='records'?{items:[]}:d.object=='session'?true:{}}};
const scope={...testClasses,uci,rpc,fs:{},poll:{add:fn=>{checkDial=fn}},view:{extend:x=>x}};
function mod(name){
 const keys=Object.keys(scope);
 return new Function(...keys,sources[name])(...keys.map(k=>scope[k]));
}
function check(b,m){if(!b)throw Error(m)}
const data={
 sms:{messages:[{proofs:[{id:1,hash:'test'}],number:'+8610000000000',time:'2026-12-15 14:32:10',text:'短信内容测试。'+'https://sample.invalid/'+'y'.repeat(140)+'\n第二行'}],sent:[]},
 apn:null,
 bands:[{current:{lte:[1,3,7],nr:[41,79]},supported:{lte:[1,2,3,4,5,7,8,12,17,18,19,20,25,26,28,32,34,38,39,40,41,42,43,48],nr:[1,2,3,5,7,8,12,20,25,28,34,38,39,40,41,48,77,78,79]},cell:0},{primary:{rat:'NR',band:41,pci:0,arfcn:504990,frequency_mhz:2524.95,rsrp:-89},neighbors:[{rat:'NR',band:79,pci:1005,arfcn:721824,frequency_mhz:4827.36,rsrp:-119}]}],
 overview:{usb_mode:'rndis',model:'COMPAL CAT Q10',operator:'中国广电',sim:'已就绪',registration:'NR SA',modem:'已就绪',interfaces:{cellular6:JSON.stringify({up:true,'ipv6-address':[{address:'2001:0db8:abcd:1234:0001:abcd:abcdef:1234',mask:64}]})}}
};
(async()=>{
 try {
 scope.validation=new (mod('validation'))();
 scope.ui=testClasses.ui=new (mod('ui'))();
 scope.form=new (mod('form'))();
 scope.q=new (mod('q10layout'))();
 const view=document.getElementById('view');
 let results=[];
 for(let key of Object.keys(data)){
  if(location.hash && location.hash.slice(1)!=key)continue;
  const v=mod(key);
  view.replaceChildren(await v.render(data[key]));if(v.addFooter)view.append(v.addFooter());
  if(key=='apn'){
   let picker=view.querySelector('.q-preset select');
   check(picker&&picker.options.length===5,'APN presets');
   picker.value='cmnet';picker.dispatchEvent(new Event('change'));
   check([...view.querySelectorAll('input')].filter(n=>n.value=='cmnet').length===3,'APN onchange');
   let input=view.querySelector('.q-preset input');input.value='custom';input.dispatchEvent(new Event('input'));check(picker.value==='','APN custom');
  }
  if(key=='bands'){
   let locks=view.querySelectorAll('.q-lock');check(locks.length===2&&!locks[0].disabled,'locks');
   locks[1].click();await new Promise(resolve=>setTimeout(resolve,5));check(seen.some(([m,a])=>m=='lock_cell'&&a.join()==='11,721824,1005'),'lock args');
  }
  if(key=='sms'){let text=view.querySelector('textarea');text.value='测试';text.dispatchEvent(new Event('input'));check(view.innerText.includes('2 / 70'),'counter');text.value='';text.dispatchEvent(new Event('input'));}
  let style=document.getElementById("q12-style"),css=style.textContent;
  for(let width of [320,360,390,428,768,1120]){
   style.textContent=css.replace(/@media\s*\(max-width:\s*(\d+)px\)/g,(_,n)=>width<=+n?'@media all':'@media not all');
   view.style.width=(width-24)+'px';view.style.maxWidth='none';
   let elements=[...view.querySelectorAll('button,.q-action,.q-grid label,input:not([type=checkbox]),select,textarea')].filter(x=>x.offsetWidth);
   let rects=elements.map(b=>b.getBoundingClientRect());
   if(view.scrollWidth>view.clientWidth+1)throw Error(key+' '+width+' overflow '+view.scrollWidth+' '+view.clientWidth);
   for(let [i,r] of rects.entries()){
    if(width<=428&&r.height<40)throw Error(key+' '+elements[i].outerHTML.slice(0,100)+' height '+r.height);
    for(let o of rects.slice(i+1))check(Math.max(r.left-o.right,o.left-r.right,r.top-o.bottom,o.top-r.bottom)>=5,key+' touching '+width+JSON.stringify([r,o])+' '+elements[i].outerHTML.slice(0,70));
   }
  }
  style.textContent=css;view.style.width='366px';results.push(key);
 }
 if(!location.hash){
  let fake={enabled:true,stop(){stopped=true}};
  Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>({getTracks:()=>[fake],getAudioTracks:()=>[fake]})}});
  window.AudioContext=class{
   constructor(){this.currentTime=0;this.destination={};}
   async resume(){} async close(){}
   createMediaStreamSource(){return {connect(){}}}
   createScriptProcessor(){return {connect(){},disconnect(){}}}
   createOscillator(){let x={frequency:{},connect(){},start(){toneHz=x.frequency.value},stop(){}};return x}
   createGain(){return {gain:{setValueAtTime(){},linearRampToValueAtTime(){}},connect(){}}}
  };
  view.replaceChildren(mod('dial').render());await new Promise(r=>setTimeout(r,10));
  let voice=view.querySelector('.talk');
  check(voice&&!voice.disabled,'voice unavailable');
  [...view.querySelectorAll('button')].find(x=>x.innerText.includes('425')).click();
  await new Promise(r=>setTimeout(r,5));check(toneHz===425,'busy');
  voice.click();await new Promise(r=>setTimeout(r,10));
  check(!fake.enabled&&!seen.some(x=>x[0]==='voice'),'prepare mute '+view.innerText.slice(-140));
  ongoing=true;await checkDial();await new Promise(r=>setTimeout(r,10));
  check(fake.enabled&&seen.some(x=>x[0]==='voice'&&x[1][0]==='open'),'connect');
  for(let k of ['1','*','#'])Array.from(view.querySelectorAll('.key')).find(el=>el.innerText===k).click();
  await new Promise(r=>setTimeout(r,400));check(seen.filter(x=>x[0]==='dtmf').map(x=>x[1][0]).join('')==='1*#'&&!view.querySelector('input').value,'DTMF');
  ongoing=false;await checkDial();check(stopped,'mic release');results.push('voice-mock');
 }
 document.title='PASS '+results.join(',')+' '+windowerror.join(';');
 }catch(e){document.title='FAIL '+e.stack.substring(0,650)}
})();})();</script></body></html>"""
(w/'ui.html').write_text(html,encoding='utf8')
for key in (sys.argv[1:] or ['']):
 with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
  f=subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-background-networking','--no-first-run','--disable-gpu','--user-data-dir='+d,'--window-size=1360,1100','--virtual-time-budget=1100','--dump-dom',*(['--screenshot='+str(w/(key+'.png'))] if key else []),(w/'ui.html').as_uri()+'#'+key],capture_output=True,timeout=20)
  dom=f.stdout.decode('utf8');result=unescape(re.findall(r'<title>(.*?)</title>',dom,re.S)[0]);print(result)
  (w/'dom.txt').write_text(dom[:dom.find('<script>window._')],encoding='utf8')
  if not result.startswith('PASS') or not result.endswith(' '):sys.exit(1)

