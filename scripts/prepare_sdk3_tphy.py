"""Q10 USB TPHY provider.

The opt-in --full-usb2-trial mode patches the USB2 side from the SDK. By
default the USB3 path is left exactly as mainline: phy_efuse_set() applies the
TX/RX/IEXT calibration with force bits, and u3_phy_instance_init() programs the
RxDetect/LFPS/CDR timers. Both were previously neutered by an SDK-derived
assumption that firmware had already tuned the U3 PHY, which left it in RxDetect.
"""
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
# The mainline phy_efuse_set() applies USB3 TX/RX impedance and IEXT-current
# calibration WITH the force bits (P3D_RG_FORCE_TX_IMPEL/RX_IMPEL) and the
# AUTO_LOAD_DIS bit. An earlier SDk-derived revision skipped this call for
# USB3 and re-applied a weaker version without the force bits, which left the
# U3 PHY uncalibrated and stuck in RxDetect. Restore the full mainline call
# for every PHY type; only the opt-in USB2 full trial changes path remain below.
assert '\tphy_efuse_set(instance);' in s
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
# The USB3 power-on calibration patch that previously lived here is removed:
# the mainline mtk_phy_power_on() already calls phy_efuse_set() (with force
# bits) for all PHY types, so the weaker no-force version it duplicated was
# both redundant and the reason U3 stayed in RxDetect.
s=re.sub(r'(\.name\s*=\s*)"mtk-tphy"',r'\1"q10-tphy-sdk"',s)
assert '"q10-tphy-sdk"' in s
(R/'port/sdk3/q10_tphy_sdk.c').write_text(s)
shutil.copyfile(K/'drivers/phy/mediatek/phy-mtk-io.h',R/'port/sdk3/phy-mtk-io.h')
print('Q10_SDK_TPHY_PREPARED')
