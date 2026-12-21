from pathlib import Path
import subprocess,tempfile
p=Path(__file__).with_name('policy.c').read_text().split('static ssize_t window_store')[0]
mock=r'''
#include <assert.h>
#include <stdio.h>
#include <errno.h>
#include <stdbool.h>
struct work_struct {int x;};
struct q10_power {struct work_struct policy;int lock,low,high,held,direct,prefer,above,below,vbus,vbat,ntc_mc,junction,sampled,verify,rest_uv,wait_ticks,status,estimate;};
#define container_of(x,t,f) ((t*)(x))
#define to_delayed_work(w) w
#define HZ 1
#define POWER_SUPPLY_STATUS_FULL 4
#define mutex_lock(x)
#define mutex_unlock(x)
#define schedule_delayed_work(a,b)
int ctrl=0x93,otg=0,fail=0;
int rd(struct q10_power *q,int n){return n==1?otg:ctrl;}
int refresh(struct q10_power *q){return fail;}
int update(struct q10_power *q,int reg,int mask,int value){
 assert(reg==2 && mask==1);ctrl=(ctrl&~mask)|value;return 0;
}
'''
test=r'''
int main(){
 struct q10_power q={.low=3860000,.high=4030000,.vbus=9000000,.vbat=3950000,.ntc_mc=22000,.junction=360};
 #define step(n) for(int i=0;i<n;i++)policy_work(&q.policy)
 step(4);assert(!q.held&&ctrl==0x93);
 q.vbat=4040000;step(2);assert(!q.held);
 step(1);assert(q.held&&ctrl==0x92);
 q.vbat=3950000;step(3);assert(!q.held&&q.rest_uv==3950000);
 q.vbat=4050000;step(30);assert(!q.held);
 step(6);assert(q.held&&!q.verify);
 q.vbat=3900000;step(6);assert(q.held);
 q.vbat=3850000;step(3);assert(!q.held&&ctrl==0x93);
 q.prefer=q.direct=true;q.vbat=3950000;step(3);assert(q.held);
 q.vbus=0;step(2);assert(!q.held&&ctrl==0x93);
 q.vbus=5000000;otg=1;step(5);assert(!q.held);
 otg=0;fail=-1;step(5);assert(!q.held);
 fail=0;q.ntc_mc=-999999;step(5);assert(!q.held);
 q.ntc_mc=25000;step(3);assert(q.held);
 q.low=0;step(1);assert(ctrl==0x93);
 ctrl=0x92;q.low=3860000;step(3);q.low=0;step(1);assert(ctrl==0x92);
 puts("WINDOW_DIRECT_RECONNECT_OK");
}
'''
with tempfile.TemporaryDirectory() as t:
 o=Path(t)/'test'
 subprocess.run(['cc','-x','c','-','-o',o],input=mock+p+test,text=True,check=True)
 subprocess.run([o],check=True)
