"""Q10 USB TPHY provider following its SDK's firmware-preserved USB3 init."""
from pathlib import Path
import re,shutil,sys
R=Path(__file__).resolve().parents[1];K=R/'build/product2/linux-6.12.118'
s=(K/'drivers/phy/mediatek/phy-mtk-tphy.c').read_text()
full='--full-usb2-trial' in sys.argv
if full:
 legacy=(R/'reference/sdk-telephony/phy-mtk-tphy.c').read_text()
 def function(text,name):
  start=text.index('static void '+name+'(');opening=text.index('{',start);depth=1;end=opening+1
  while depth:
   depth+=(text[end]=='{')-(text[end]=='}');end+=1
  return start,end,text[start:end]
 # MT6890's SDK programs its shared reference PLL in the USB2 property path.
 # Keep those exact register sequences, including power on/off, rather than
 # applying initialization intended for later MediaTek PHY generations.
 names=['u2_phy_instance_init','u2_phy_instance_power_on','u2_phy_instance_power_off','u2_phy_instance_exit','u2_phy_props_set']
 macros={m.group(1):m.group(0) for m in re.finditer(r'^#define\s+(\w+)(?:\([^\n]*?\))?[^\n]*(?:\\\n[^\n]*)*',legacy,re.M)}
 needed=set()
 def dependencies(text):
  for word in re.findall(r'\b[A-Za-z_]\w*\b',text):
   if word in macros and word not in needed:
    needed.add(word);dependencies(macros[word])
 for name in names:dependencies(function(legacy,name)[2])
 def prefix(text):
  return re.sub(r'\b[A-Za-z_]\w*\b',lambda m:'Q10_'+m[0] if m[0] in needed else m[0],text)
 defines='\n/* GPL FG360 SDK register definitions for the Q10 USB2 sequences. */\n'+'\n'.join(prefix(macros[n]) for n in sorted(needed))+'\n'
 s=s.replace('struct mtk_phy_instance {',defines+'\nstruct mtk_phy_instance {',1)
 s=s.replace('\tint eye_src;','\tint eye_rev6, eye_disc, rx_sqth;\n\tint eye_src;',1)
 for name in names:
  start,end,_=function(s,name);s=s[:start]+prefix(function(legacy,name)[2])+s[end:]
 needle='\tinstance->bc12_en = device_property_read_bool(dev, "mediatek,bc12");';assert needle in s
 s=s.replace(needle,'''\t/* Values explicitly present in this Q10's stock device tree. */
 \tinstance->eye_rev6 = 1; instance->rx_sqth = 5;
 \tdevice_property_read_u32(dev, "mediatek,eye-rev6", &instance->eye_rev6);
 \tdevice_property_read_u32(dev, "mediatek,eye-disc", &instance->eye_disc);
 \tdevice_property_read_u32(dev, "mediatek,rx-sqth", &instance->rx_sqth);
 '''+needle)
needle='\tphy_efuse_set(instance);';assert s.count(needle)==1
s=s.replace(needle,'\tif (instance->type != PHY_TYPE_USB3'+(' && instance->type != PHY_TYPE_USB2' if full else '')+')\n\t\tphy_efuse_set(instance);')
if full:s=s.replace('\t\ths_slew_rate_calibrate(tphy, instance);','\t\t/* SDK preserves its programmed USB2 slew settings. */')
needle='\t\tu3_phy_instance_init(tphy, instance);';assert s.count(needle)==1
# Stock Q10: the USB3 PHY must be initialised by the driver. This function is
# the one that programs the RxDetect timers (U3P_U3_PHYD_RXDET1/RXDET2), the
# LFPS wake threshold, the CDR limits and the XSQ/XTAL gating. An earlier
# SDK-derived build replaced this call with a no-op on the theory that the
# firmware had already tuned the PHY; that skipped the RxDetect programming
# itself, which is exactly the state the link was reported stuck in. Mainline
# behaviour is restored; nothing about the USB2 path changes.
assert 'u3_phy_instance_init(tphy, instance);' in s
# SDK writes only nonzero efuse fields, with neither FORCE_IMP nor AUTO_LOAD_DIS.
needle='\tswitch (instance->type) {\n\tcase PHY_TYPE_USB2:'
start=s.index('static void phy_efuse_set(')
pos=s.index(needle,start)
# The USB3 power-on is a no-op in this generation. Add the SDK calibration
# alongside the mainline power callback, without touching USB2's established path.
start=s.index('static int mtk_phy_power_on(');end=s.index('\n}',start)
body=s[start:end]
needle='\treturn 0;';assert needle in body
body=body.replace(needle,'''\tif (instance->type == PHY_TYPE_USB2 && instance->efuse_sw_en && instance->efuse_intr)
\t\tmtk_phy_update_field(instance->u2_banks.com + U3P_USBPHYACR1, PA1_RG_INTR_CAL, instance->efuse_intr);
\tif (instance->type == PHY_TYPE_USB3 && instance->efuse_sw_en) {
\t\tstruct u3phy_banks *b = &instance->u3_banks;
\t\tif (instance->efuse_intr)
\t\t\tmtk_phy_update_field(b->phya + U3P_U3_PHYA_REG0, P3A_RG_IEXT_INTR, instance->efuse_intr);
\t\tif (instance->efuse_rx_imp)
\t\t\tmtk_phy_update_field(b->phyd + U3P_U3_PHYD_IMPCAL1, P3D_RG_RX_IMPEL, instance->efuse_rx_imp);
\t\tif (instance->efuse_tx_imp)
\t\t\tmtk_phy_update_field(b->phyd + U3P_U3_PHYD_IMPCAL0, P3D_RG_TX_IMPEL, instance->efuse_tx_imp);
\t}
'''+needle)
if not full:
 body=body.replace('\tif (instance->type == PHY_TYPE_USB2 && instance->efuse_sw_en && instance->efuse_intr)\n\t\tmtk_phy_update_field(instance->u2_banks.com + U3P_USBPHYACR1, PA1_RG_INTR_CAL, instance->efuse_intr);\n','')
s=s[:start]+body+s[end:]
s=re.sub(r'(\.name\s*=\s*)"mtk-tphy"',r'\1"q10-tphy-sdk"',s)
assert '"q10-tphy-sdk"' in s
(R/'port/sdk3/q10_tphy_sdk.c').write_text(s)
shutil.copyfile(K/'drivers/phy/mediatek/phy-mtk-io.h',R/'port/sdk3/phy-mtk-io.h')
print('Q10_SDK_TPHY_PREPARED')
