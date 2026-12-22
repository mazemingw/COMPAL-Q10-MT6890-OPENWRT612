// Offline Lab39 uplink. Exercise the shipped pump + audio callback on a virtual clock.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert');
const js=fs.readFileSync(path.join(__dirname,'dial.js'),'utf8');
function part(begin,end){let i=js.indexOf(begin),j=js.indexOf(end,i);assert(i>=0&&j>i);return js.slice(i,j)}
const size=128;
const make=new Function('a','media','setTimeout','performance','rate',
 'const bridge=a,info={},metrics={},play=()=>{},stop=msg=>{throw Error(msg)};'+
 part('function makeFramer','return view.extend')+part('function enqueue','function prepare()')+
 'return [pump,makeFramer(rate,f=>enqueue(a,f,0,a.ctx.currentTime))]');
const fd=fs.openSync(process.argv[2],'w');
function word(n){let b=Buffer.alloc(4);b.writeUInt32LE(n);fs.writeSync(fd,b)}
async function simulate(rate,stall,offset,block,extra=0){
 let a={ctx:{sampleRate:rate},generation:0,maxRtt:0,highGap:0,skipped:0,queue:[]},now=0,idx=0,next=0,delay=0,lost=0;
 const media=async(op,key,pcm)=>{
  const data=Buffer.from(pcm,'base64');
  assert.equal(data.length%640,0);assert(data.length<=6400);
  delay=(stall&&idx++%20===10)?stall:12;
  // Slow request first leg, serial replies. Preserve arrival order.
  word(Math.round(now+(delay-6))*1000);word(data.length);fs.writeSync(fd,data);
  return {ul:1,dl:1};
 };
 let [start,feed]=make(a,media,(_,ms)=>{next=now+ms},{now:()=>now},rate);
 word(rate);word(stall);word(offset);word(block);word(extra);
 const x=new Float32Array(size),out=new Float32Array(size);
 let samples=0;
 while(next<30000){
  now=next;
  while((samples+size)*1000/rate<=now){
   for(let k=0;k<size;k++)x[k]=.32*Math.cos(2*Math.PI*997*samples++/rate);
   a.ctx.currentTime=samples/rate;feed(x);
  }
  a.ctx.currentTime=now/1000;
  let p=start(a);now+=delay;await p;
 }
 word(0xffffffff);word(a.skipped*320);
}
(async()=>{
 for(let rate of [48000,44100,16000]){
  for(let stall of [0,80,120,160,260]){
   for(let off of [0,5,10,15])await simulate(rate,stall,off,20);
  }
 }
 for(let block of [10,40])for(let stall of [0,120,260])await simulate(48000,stall,5,block);
 for(let n of [1,2,5,10])await simulate(48000,0,5,20,n);
 fs.closeSync(fd);
})();

