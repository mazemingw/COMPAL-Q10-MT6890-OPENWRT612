/* Q10: expose actual peer TX firmware rate and last received peer RX descriptor.
 * Firmware wire layout is HostCmd_CMD_PEER_TX_RATE_QUERY (0x0285): MAC + 3 bytes.
 */
static bool q10_decode_peer_rate(u8 index,u8 info,u8 ext,struct rate_info *r)
{
 static const u16 legacy[]={10,20,55,110,60,90,120,180,240,360,480,540};
 unsigned int format=info&3,bw=(info>>2)&3,gi=((info>>4)&1)|((info>>6)&2);
 memset(r,0,sizeof(*r));
 r->bw=bw==3?RATE_INFO_BW_160:bw==2?RATE_INFO_BW_80:bw==1?RATE_INFO_BW_40:RATE_INFO_BW_20;
 if(!format){if(index>=ARRAY_SIZE(legacy))return false;r->legacy=legacy[index];return true;}
 if(format==1){if(index>32)return false;r->flags=RATE_INFO_FLAGS_MCS;r->mcs=index;}
 else {r->nss=(index>>4)+1;r->mcs=index&15;if(r->nss>8)return false;
  if(format==2){if(r->mcs>9)return false;r->flags=RATE_INFO_FLAGS_VHT_MCS;}
  else {if(r->mcs>11)return false;r->flags=RATE_INFO_FLAGS_HE_MCS;r->he_gi=gi==3?NL80211_RATE_INFO_HE_GI_3_2:gi==2?NL80211_RATE_INFO_HE_GI_1_6:NL80211_RATE_INFO_HE_GI_0_8;r->he_dcm=ext&1;}
 }
 if(format!=3 && (info&16))r->flags|=RATE_INFO_FLAGS_SHORT_GI;
 return true;
}
static void q10_fill_peer_rates(moal_private *priv,const u8 *mac,const sta_stats *stats,struct station_info *sinfo)
{
 mlan_ioctl_req *req;mlan_ds_misc_cfg *cfg;mlan_status status;u8 *b;unsigned int len;
 if(stats->q10_rx_valid && q10_decode_peer_rate(stats->q10_rx_rate,stats->q10_rx_info,stats->q10_rx_ext,&sinfo->rxrate))
  sinfo->filled|=BIT_ULL(NL80211_STA_INFO_RX_BITRATE);
 req=woal_alloc_mlan_ioctl_req(sizeof(*cfg));if(!req)return;
 cfg=(mlan_ds_misc_cfg *)req->pbuf;cfg->sub_command=MLAN_OID_MISC_HOST_CMD;
 req->req_id=MLAN_IOCTL_MISC_CFG;req->action=MLAN_ACT_SET;
 cfg->param.hostcmd.len=17;b=cfg->param.hostcmd.cmd;
 memset(b,0,17);b[0]=0x85;b[1]=0x02;b[2]=17;memcpy(b+8,mac,ETH_ALEN);
 status=woal_request_ioctl(priv,req,MOAL_IOCTL_WAIT);
 len=cfg->param.hostcmd.len;
 if(status==MLAN_STATUS_SUCCESS && len>=17 && !b[6] && !b[7] && !memcmp(b+8,mac,ETH_ALEN) && q10_decode_peer_rate(b[14],b[15],b[16],&sinfo->txrate))
  sinfo->filled|=BIT_ULL(NL80211_STA_INFO_TX_BITRATE);
 if(status!=MLAN_STATUS_PENDING)kfree(req);
}
