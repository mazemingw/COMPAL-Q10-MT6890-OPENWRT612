const assert=require('node:assert/strict'),fs=require('node:fs');
const code=fs.readFileSync(__dirname+'/../../out/lab45/taier.js','utf8');
global.document={hidden:false};
const nodes={},dots=[];
function E(tag,attr={},kids=[]){
 const el={tag,attr,kids,style:{},options:kids,appendChild(x){kids.push(x)},replaceChildren(){kids.length=0},
  setAttribute(k,v){attr[k]=v},addEventListener(k,f){this[k]=f},getContext(){
   if(+attr.width!==960)return null;
   return new Proxy({clearRect(){dots.length=0},arc(x,y){dots.push([x,y])}},{get:(o,k)=>o[k]||(()=>{})});
  }};
 if(attr.class)nodes[attr.class]=el;
 return el;
}
let tick,v={state:'running',mode:'multi',user_ip:'203.0.113.9',phase:'up',samples:[6,3],
 rows:[{family:'IPv4',multi_down:'100',multi_down_samples:[0,96,74]}]};
const app=new Function('view','rpc','poll','E','window',code)({extend:x=>x},{declare:()=>async()=>v},{add:f=>tick=f},E,{matchMedia:()=>({matches:true})});
(async()=>{
 app.render();await new Promise(resolve=>setImmediate(resolve));
 assert.match(nodes['ts-ip'].textContent,/203\.0\.113\.9/);
 assert.equal(dots.length,5);assert.ok(dots[1][1]<dots[2][1]);
 assert.equal(dots[0][0],dots[3][0]);
 v.state='done';Object.assign(v.rows[0],{multi_up:'4',multi_up_samples:[6,3],single_down:'20',single_down_samples:[20]});
 await tick();assert.equal(dots.length,1);
 nodes['ts-extra'].kids[1].click();assert.equal(dots.length,5);
 assert.equal(nodes['ts-split'].kids[1],nodes['ts-trend']);
 console.log('PASS packaged Taier IP, live upload, completed download, zero samples and switching modes');
})().catch(e=>{console.error(e);process.exitCode=1});
