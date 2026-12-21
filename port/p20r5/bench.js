var bench=data[6]||{};
var value=E('span');
var run=E('button',{class:'btn cbi-button',type:'button',style:'margin-left:0.8em'},['开始测试']);
function paint(b){
 run.disabled=b.state==='running'||!b.state;
 value.textContent=b.state==='done'?Number(b.score).toFixed(2)+' 次/秒':b.state==='running'?'测试中，请保持设备空闲…':b.state==='failed'?'校验失败，请空闲时重试':b.state==='idle'?'尚未测试':'暂不可用';
}
run.onclick=async function(){
 run.disabled=true;
 try{paint(await startBench());}catch(e){paint({state:'failed'});}
};
paint(bench);
fields.splice(8,0,'CoreMark 1.0 · 单线程',E('span',{},[value,run]));
