local function fastcharge(r)
 local log=trim(read('/tmp/q10/charge-state'))
 if log:find('disabled or host',1,true) then return '已关闭或处于 USB 主机模式' end
 if log:find('USB disconnect failed',1,true) or log:find('USB reconnect failed',1,true) or log:find('USB state still busy',1,true) then return 'USB 状态清理未完成，请查看系统日志' end
 if log:find('clearing stale',1,true) then return '正在清理拔线后残留的 USB 连接' end
 if not r.vbus_uv or r.vbus_uv<4000000 then return '未检测到外部供电' end
 if r.vbus_uv>=8100000 and r.vbus_uv<=9900000 then return '已测得 9 V 档输入' end
 if log:find('skip attached',1,true) then
  if log:find('carrier=1',1,true) or log:find('configured',1,true) then return 'USB 数据连接仍在，暂不请求升压' end
  return '等待 Type-C 受电和 USB 数据空闲'
 end
 if log:find('skip source=',1,true) then return '当前电源类型不满足快充检测条件' end
 if log:find('retry budget',1,true) then return '已尝试 3 次，保持普通充电' end
 if log:find('waiting for battery',1,true) then
  if r.adc_error~=0 then return '等待有效的电源采样' end
  if r.bypass==1 or r.status~=1 then return '等待芯片进入充电状态' end
  if r.vbat_uv<3300000 or r.vbat_uv>4250000 then return '等待电池电压进入快充范围' end
  if not r.ntc_mc or r.ntc_mc<10000 or r.ntc_mc>40000 then return '等待电池温度满足条件' end
  if not r.charger_junction_decic or r.charger_junction_decic<0 or r.charger_junction_decic>700 then return '等待充电芯片温度满足条件' end
  return '等待输入电压和充电状态稳定'
 end
 if log:match('^attempt=') then return '正在复检专用充电口 · 第 '..log:match('attempt=(%d+)')..' 次' end
 if log:match('^confirmed DCP') then return '已确认专用充电口，等待输入电压变化' end
 if log:find('refused',1,true) or log:find('release failed',1,true) then return '驱动未批准本次操作，请查看系统日志' end
 if log:match('^recheck') then return '专用充电口尚未确认，等待复检' end
 if log:match('^9V not') then return '升压或保护条件未通过，等待复检' end
 return '等待快充检测'
end
