/* All calls hold q->lock. IAICR is a ceiling, never a request to draw the
 * full adapter rating. Preserve the board ILIM pin, OCP, 50E CV cap and safety timer. */
static int limit_restore(struct q10_power *q)
{
 int e=0;
 if(!q->limits)return 0;
 /* Always attempt both reductions, including after a partial I2C write. */
 e|=checked(q,7,0xfc,q->saved_i[2]);
 e|=checked(q,3,0xfe,(8<<2)|2);
 if(!e)e=checked(q,2,0x0c,q->saved_i[0]);
 if(!e)e=checked(q,3,0xfe,q->saved_i[1]);
 if(e)return -EIO;
 q->limits=false;q->sampled=0;
 return 0;
}
static int charge_ma(int c7)
{
 int ma=((c7>>2)+1)*100;
 return ma>5000?5000:ma;
}
static int limit_write(struct q10_power *q,int in,int bat)
{
 int code=((in-100)/50<<2)|2,ichg=(bat/100-1)<<2;
 if(bat<100 || bat>5000 || in<500 || in>3000 ||
    in%50 || bat%100)return -EINVAL;
 if(bat<q->now_bat && checked(q,7,0xfc,ichg))return -EIO;
 if(checked(q,3,0xfe,code) || checked(q,2,0x0c,8))return -EIO;
 if(bat>=q->now_bat && checked(q,7,0xfc,ichg))return -EIO;
 q->now_in=in;q->now_bat=bat;q->sampled=0;
 return 0;
}
static int limit_default(struct q10_power *q)
{
 q->target_in=1500;q->target_bat=charge_ma(q->saved_i[2]);
 return limit_write(q, q->now_in>1500?1500:q->now_in,
                    q->now_bat>q->target_bat?q->target_bat:q->now_bat);
}
static int limit_begin(struct q10_power *q)
{
 int c2=rd(q,2),c3=rd(q,3),c7=rd(q,7);
 if(c2<0 || c3<0 || c7<0 || (c2&0x13)!=0x13 || !fast_input(q) ||
    !source_ok(rd(q,19)) || !fast_battery(q) || q->board ||
    q->vbus<8100000 || q->vbus>9900000)return -EAGAIN;
 q->saved_i[0]=c2;q->saved_i[1]=c3;q->saved_i[2]=c7;
 if(charge_ma(c7)>2100)q->saved_i[2]=0x50;
 q->now_in=750;q->now_bat=charge_ma(c7);
 q->limits=true;
 if(q->raw==4 && !q->paused && (c2&0x0c)==4){
  /* Keep CHG_TYP for a confirmed DCP. Do not override it. */
  q->auto_limit=true;q->target_in=0;q->now_in=0;
  q->target_bat=q->now_bat;
  return 0;
 }
 return limit_default(q);
}
static int limit_tick(struct q10_power *q)
{
 int p=rd(q,0x50),c2=rd(q,2),c3=rd(q,3),c7=rd(q,7);
 int in=q->now_in,bat=q->now_bat;
 if(q->auto_limit)
  return p<0 || c2<0 || c3<0 || c7<0 || (p&0x40) || (c2&0x1f)!=0x17 ? -EIO : 0;
 if(p<0 || c2<0 || c3<0 || c7<0 || (c2&0x1f)!=0x1b ||
    !(c3&2) || ((c3>>2)*50+100)!=in || charge_ma(c7)!=bat ||
    (p&0x40) || q->ibus>(in+200)*1000 || q->ibat>(bat+200)*1000)
  return -EIO;
 if(in<q->target_in)in+=250;
 if(in>q->target_in)in=q->target_in;
 if(bat<q->target_bat)bat+=200;
 if(bat>q->target_bat)bat=q->target_bat;
 if(in==q->now_in && bat==q->now_bat)return 0;
 if(!fast_input(q) || !source_ok(rd(q,19)))return -EAGAIN;
 return limit_write(q,in,bat);
}
