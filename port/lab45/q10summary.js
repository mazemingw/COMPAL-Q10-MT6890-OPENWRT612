'use strict';
'require baseclass';
'require rpc';
return baseclass.extend({
 reader(method) {
  const query=rpc.declare({object:'q10',method,expect:{},nobatch:true});
  let pending;
  async function read() {
   let reply=await query();
   if(reply && reply.busy){
    await new Promise(done=>setTimeout(done,480));
    reply=await query();
   }
   if (!reply || !reply.sample || !Number.isFinite(reply.age) || reply.age<0 || reply.age>12) return {busy:true};
   return Object.assign({},reply.sample,{age:reply.age, stale:reply.age>=4});
  }
  return ()=> {
   if(!pending)pending=read().catch(()=>({busy:true})).finally(()=>{pending=null;});
   return new Promise(resolve=>{
    const timer=setTimeout(()=>resolve({busy:true}),1250);
    pending.then(value=>{clearTimeout(timer);resolve(value);});
   });
  };
 }
});
