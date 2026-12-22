function M.eta(r)
 if not r.available or r.cell_50e~=1 or r.cv_fault==1 or not r.eta_mode then return end
 local m=r.eta_mode
 if r.bypass==1 and r.vbus_uv and r.vbus_uv>=4300000 then m=3 end
 if m==1 then r.time_label='预计可用'
 elseif m==2 then
  r.time_label=r.eta_limit and r.eta_limit<100 and ('预计充至 '..r.eta_limit..'%') or '预计充满'
 else
  r.time_label='电池状态'
  r.time_text=({[0]='暂未充电',[3]='直供中 · 暂停充电',[4]='已充满'})[m] or '等待采样'
  return
 end
 local minutes=r.eta_min or 0
 if m==2 and (r.adc_error==1 or not r.ibat_ua or r.ibat_ua<50000) then
  r.time_text='等待稳定充电电流'
 elseif minutes<=0 then
  r.time_text=m==1 and '正在学习耗电速度' or '正在估算'
 else
  if minutes>=15 then minutes=math.floor((minutes+2)/5)*5 end
  local h=math.floor(minutes/60)
  local n=minutes%60
  r.time_text='约 '..(h>0 and (h..' 小时') or '')..(n>0 and ((h>0 and ' ' or '')..n..' 分钟') or '')
 end
end
