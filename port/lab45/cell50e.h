/* SPDX-License-Identifier: GPL-2.0-only */
/* RT9467 DS-02 pp.9,32,46. Single 21700/50E cell, 4200 mV maximum.
 * Allow +1% DC regulation error: 4150 * 1.01 = 4191.5 mV.
 * Never raise an existing lower CV. Keep reserved bits and verify writes.
 * CHG_CTRL5 (OTG voltage) is unrelated. Called under lock or before publish. */
#define CELL_CV_MV 4150
#define CELL_CV_CODE ((CELL_CV_MV - 3900) / 10)
static int cell_field(struct q10_power *q, int reg, int mask, int val)
{
 int v=rd(q,reg);
 if(v<0)return v;
 if((v&mask)==val)return 0;
 if(i2c_smbus_write_byte_data(q->client,reg,(v&~mask)|val)<0)return -EIO;
 v=rd(q,reg);
 return v<0 || (v&mask)!=val ? -EIO : 0;
}

static int cell_verify(struct q10_power *q)
{
 int v=rd(q,4);
 if(v<0)return v;
 if((v>>1)>CELL_CV_CODE){
  if(cell_field(q,4,0xfe,CELL_CV_CODE<<1))return -EIO;
  v=rd(q,4);
  if(v<0 || (v>>1)>CELL_CV_CODE)return -EIO;
 }
 /* No positive IR voltage offset, including settings inherited from LK. */
 if(cell_field(q,0x1a,0x3f,0))return -EIO;
 q->cv_mv=3900+10*(v>>1);
 return 0;
}

static int cell_guard(struct q10_power *q)
{
 if(!q->cv_fault && (!cell_verify(q) || !cell_verify(q)))return 0;
 /* A persistent fault must never be undone by the window/OTG policy. */
 if(!q->cv_fault)
  dev_err(&q->client->dev,"Lab45 50E CV verification failed, inhibiting charge\n");
 q->cv_fault=true;
 q->cv_mv=0;
 if(cell_field(q,2,1,0))
  dev_err_ratelimited(&q->client->dev,"Lab45 cannot confirm CHG_EN off\n");
 return -EIO;
}
