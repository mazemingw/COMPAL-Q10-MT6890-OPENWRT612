/* SPDX-License-Identifier: GPL-2.0-only */
static int q10_rf_apply(struct q10_rf *rf)
{
 u8 old[ARRAY_SIZE(q10_rf_fields)],now_value,wanted,back;
 int i,ret,attempted=0;
 /* Complete preflight first: a read failure here must perform no writes. */
 for(i=0;i<(int)ARRAY_SIZE(q10_rf_fields);i++) {
  ret=rf_read(rf,q10_rf_fields[i].address,&old[i]);if(ret)return ret;
 }
 for(i=0;i<(int)ARRAY_SIZE(q10_rf_fields);i++) {
  wanted=(old[i]&~q10_rf_fields[i].mask)|q10_rf_fields[i].value;
  if(wanted==old[i])continue;
  attempted=i+1;
  ret=rf_write(rf,q10_rf_fields[i].address,wanted);if(ret)goto rollback;
  ret=rf_read(rf,q10_rf_fields[i].address,&back);if(ret)goto rollback;
  if(back!=wanted){ret=-EIO;goto rollback;}
 }
 return 0;
rollback:
 for(i=attempted-1;i>=0;i--) {
  int restore=rf_read(rf,q10_rf_fields[i].address,&now_value);
  if(!restore) {
   wanted=(now_value&~q10_rf_fields[i].mask)|(old[i]&q10_rf_fields[i].mask);
   restore=rf_write(rf,q10_rf_fields[i].address,wanted);
  }
  if(restore) dev_err(&rf->sdev->dev,"RF LP rollback failed at %04x: %d\n",q10_rf_fields[i].address,restore);
 }
 return ret;
}
