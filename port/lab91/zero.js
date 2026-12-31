 const zeroRead=rpc.declare({object:'q10',method:'power_zero',params:['part'],expect:{}});
 const zeroNote=q.note('电量首次显示 0% 后，每 5 秒保存一次有效电压，直到关机。重启后仍可导出。最后一条记录是断电前的采样，无法直接确定电芯容量。');
 const zeroButton=q.btn('导出 0% 电压记录',async()=>{
  zeroButton.disabled=true;
  try{
   let csv='';
   for(const base of [0,16]){
    let data='',size=0;
    for(let n=0;n<16;n++){
     const r=await zeroRead(base+n);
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
   if(!csv||csv.trim().split('\n').length<2){zeroNote.textContent='尚无 0% 电压记录。';return}
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
   a.download='Q10-Lab91-zero-voltage.csv';
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
   zeroNote.textContent='已导出 '+(csv.trim().split('\n').length-1)+' 条记录。vbat_uv 是实测电压，单位为微伏。';
  }catch(e){zeroNote.textContent='读取失败或日志刚发生轮换，请重试。'}
  finally{zeroButton.disabled=false}
 });
