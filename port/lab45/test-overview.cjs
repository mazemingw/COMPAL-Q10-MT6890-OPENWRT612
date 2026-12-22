const assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
const dir=process.argv[2];
function E(tag,attr,children=[]){
 const list=[].concat(children);
 return {tag,list,appendChild(c){list.push(c)},get text(){return list.map(x=>x?.text??x).join(' ')}};
}
function view(name){
 const src=fs.readFileSync(path.join(dir,name+'.js'),'utf8');
 return new Function('baseclass','rpc','uci','E','_','L',src)(
  {extend:x=>x},{declare:()=>()=>{}},{get:()=>null},E,x=>x,{isObject:x=>!!x&&typeof x==='object'});
}
const sys=view('10_system'),radio=view('15_q10_radio');
String.prototype.format=function(x){return String(x)};
const cpu=(total_ticks,idle_ticks,uptime)=>sys.render([{release:{target:'armsr/armv8'}},{uptime},{},0,null,
 {current_mhz:1234,dvfs:'active',governor:'schedutil',total_ticks,idle_ticks},{},{kernel_lab:'Lab45'}]);
const first=cpu(1000,800,100);
assert.doesNotMatch(first.text,/CPU 调频|schedutil|Target Platform|armsr/);
assert.match(first.text,/CPU 实测频率 1234 MHz/);
assert.match(first.text,/CPU 使用率 采样中…$/);
assert.match(cpu(3000,2300,105).text,/CPU 使用率 25\.0%$/);
assert.match(cpu(5000,2300,110).text,/CPU 使用率 100\.0%$/);
assert.match(cpu(7000,4300,115).text,/CPU 使用率 0\.0%$/);
assert.match(cpu(7000,4300,115).text,/采样中…$/);
assert.match(cpu(80,40,2).text,/采样中…$/);
assert.match(cpu(15080,8040,45).text,/采样中…$/);
assert.match(cpu().text,/未取得读数$/);
function cell(band_pci,...widths){
 return radio.render({band_pci,carriers:widths.map(dl_bw_mhz=>({dl_bw_mhz}))}).list[2].text;
}
assert.equal(cell('78+78（191+191）',100,100),'频段（PCI）（BW） 78+78（191+191）（100+100MHz）');
assert.match(cell('41+79（783+530）',100,undefined),/（100\+—MHz）$/);
assert.match(cell('3（10）',1.4),/（1\.4MHz）$/);
assert.match(cell('3（10）',undefined),/（带宽未报告）$/);
assert.match(cell(null),/ 未报告$/);
console.log('PASS CPU sampling, resets, row order, BW, missing reports');
