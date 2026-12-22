"""Headless regression in an isolated Chrome profile, synthetic mic and stub RPC only."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
import tempfile, subprocess, time, os, sys
out=Path(__file__).resolve().parents[2]/'out/lab39'
app=os.environ.get("Q10_CHROME",r'C:\Program Files\Google\Chrome\Application\chrome.exe')
html="""<!doctype html><meta charset="utf-8"><body style="width:355px">
<script>
const report=s=>fetch('/result',{method:'POST',body:s});
const pause=n=>new Promise(r=>setTimeout(r,n));
const assert=(v,s)=>{if(!v)throw Error(s+' '+document.body.innerText.slice(0,240))};
function E(k,a={},cs=[]){const n=document.createElement(k);
 for(let [key,v] of Object.entries(a||{}))n.setAttribute(key,v);
 for(const c of [].concat(cs))if(c!=null)n.append(c);
 return n;
}
let active=false,track,frameCount=0,muted=0,closed=0,bad=0,aborted=false,source;
const q={btn:(t,f)=>E('button',{},t),page:(t,c)=>E('div',{},c),panel:(t,c)=>E('div',{},c),tools:c=>E('div',{},c),note:t=>E('div',{},t||'')};
const poll={add(){}},view={extend:m=>m},rpc={declare:({method})=>async(op,key,pcm)=>{
 if(method==='voice'){
  if(op==='frame'&&pcm){const b=atob(pcm);if(b.length%640||b.length>6400)bad++; if([...b].some(c=>c.charCodeAt(0)>0))frameCount++;}
  if(op==='mute')muted++;
  if(op==='close')closed++;
  return {ul:10,dl:10,queued_ms:80,target_ms:80,underruns:0,gap_ms:0,dropped_ms:0,large_requests:0,max_request_ms:20};
 }
 if(method==='dial')active=true;
 if(method==='hangup')active=false;
 if(method==='call_status')return {active,state:active?0:null};
 if(method==='power_history')return {samples:'55,42,2\\n54,43,2\\n3,60,1\\n2,60,1\\n1,60,1\\n0,59,1\\n'};
 if(method==='power')return {available:true,percent:59,vbat_uv:3890000,vbus_uv:0,time_label:'预计可用',time_text:'约 4 小时'};
 return {ok:true};
}};
const render=async name=>new Function('view','rpc','poll','q','E',await (await fetch('/'+name+'.js')).text())(view,rpc,poll,q,E).render({});
const button=t=>[...document.querySelectorAll('button')].find(e=>e.textContent===t);
(async()=>{
 if(location.hash==='#compat')Object.defineProperty(window,'AudioWorkletNode',{value:undefined});
 source=new AudioContext();let osc=source.createOscillator(),dest=source.createMediaStreamDestination();
 osc.frequency.value=997;osc.connect(dest);osc.start();
 Object.defineProperty(navigator.mediaDevices,'getUserMedia',{value:async()=>{track=dest.stream.getAudioTracks()[0];return dest.stream}});
 document.body.append(await render('dial'));
 await pause(120);assert(track&&!track.enabled,'pre-call microphone');
 document.querySelector('input[type=tel]').value='10000';button('拨打').click();await pause(1350);
 assert(track.enabled&&frameCount>8&&!bad,'framing');
 assert(document.querySelector('details').textContent.includes(location.hash?'兼容采集':'AudioWorklet'),'capture mode');
 button('静音').click();await pause(180);assert(!track.enabled&&muted>0,'muting');
 const count=frameCount;await pause(140);assert(frameCount===count,'mute leakage');
 button('取消静音').click();await pause(300);assert(frameCount>count,'resume');
 button('挂断').click();await pause(140);assert(track.readyState==='ended'&&closed&&!active,'release');
 document.body.append(await render('power'));await pause(150);
 const c=document.querySelector('canvas');
 assert(c&&c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(x=>x),'empty chart');
 const span=document.querySelector('select[aria-label="查看时长"]');span.value='1';span.onchange();
 const r=c.getBoundingClientRect();c.dispatchEvent(new PointerEvent('pointerdown',{clientX:r.left+42+(r.width-56)*5/60}));
 assert(document.body.innerText.includes('55 分钟前')&&document.body.innerText.includes('约 4 小时'),'history lookup');
 report('PASS '+(location.hash||'worklet')+' frames='+frameCount+' muted='+muted+' release chart 1h cursor ETA');
})().catch(e=>report('FAIL '+e.stack));
</script>"""
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path=='/':data=html.encode()
  elif self.path in ['/dial.js','/power.js']:data=(out/self.path[1:]).read_bytes()
  else:return self.send_error(404)
  self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8" if self.path=='/' else 'text/javascript; charset=utf-8');self.end_headers();self.wfile.write(data)
 def do_POST(self):
  self.server.result=self.rfile.read(min(4096,int(self.headers['Content-Length']))).decode()
  self.send_response(204);self.end_headers()
for fragment in ('','#compat'):
 with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile,HTTPServer(('127.0.0.1',0),H) as srv:
  srv.timeout=.3;srv.result=''
  proc=subprocess.Popen([app,'--headless','--no-first-run','--disable-background-networking','--user-data-dir='+profile,'--autoplay-policy=no-user-gesture-required','--mute-audio','--use-fake-device-for-media-stream','http://127.0.0.1:%d/'%srv.server_port+fragment],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
  try:
   end=time.time()+15
   while not srv.result and time.time()<end:srv.handle_request()
   print(srv.result or 'No result')
   assert srv.result.startswith('PASS')
  finally:
   proc.terminate();proc.wait(timeout=5)
