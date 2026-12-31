 const diagRead=rpc.declare({object:'q10',method:'power_diag',params:['part'],expect:{}});
 const diagNote=q.note('时钟有效后首次自动开启 24 小时。重启后沿用原截止时间。每分钟保存一次供电读数，未取得的读数留空。');
 const diagButton=q.btn('导出 24 小时供电记录',async()=>{
  diagButton.disabled=true;
  try{
   let csv='';
   for(const base of [0,16]){
    let data='',size=0;
    for(let n=0;n<16;n++){
     const r=await diagRead(base+n);
     if(r.error||typeof r.data!=='string'||!Number.isInteger(r.size))throw Error();
     if(!n)size=r.size;
     if(r.size<size)throw Error();
     data+=r.data;
     if(data.length>=size)break;
     if(r.data.length!==32768)throw Error();
    }
    if(!data)continue;
    if(!data.startsWith('boot_id,unix_s,'))throw Error();
    data=data.slice(0,size);
    data=data.slice(0,data.lastIndexOf('\n')+1);
    csv+=csv?data.slice(data.indexOf('\n')+1):data;
   }
   if(!csv||csv.trim().split('\n').length<2){diagNote.textContent='尚无 24 小时供电记录。';return}
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
   a.download='Q10-Lab91-power-24h.csv';
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
   diagNote.textContent='已导出 '+(csv.trim().split('\n').length-1)+' 条记录。vsys_mv 单位为毫伏，vbus_uv 单位为微伏。';
  }catch(e){diagNote.textContent='读取失败或日志刚发生轮换，请重试。'}
  finally{diagButton.disabled=false}
 });
 const diagState=q.note('正在读取记录状态…');
 const diagRefresh=()=>diagRead(32).then(r=>{
  diagState.textContent=r.waiting?'等待有效时钟或首次采样':Number.isFinite(r.remaining)?
   (r.remaining>0?'诊断落盘已开启，剩余约 '+Math.ceil(r.remaining/60)+' 分钟。':'诊断落盘已停止，已有文件仍可导出。'):'暂时无法读取记录状态';
 }).catch(()=>{diagState.textContent='暂时无法读取记录状态'});
 diagRefresh();poll.add(diagRefresh,60);
 const diagPanel=q.panel('24 小时诊断',[diagState,diagNote,q.tools([diagButton])]);
