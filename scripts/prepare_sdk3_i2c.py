"""Build a live-loadable Q10 I2C variant with SDK v2 interrupt/DMA routing."""
from pathlib import Path
import re
R=Path(__file__).resolve().parents[1]
p=R/'build/product2/linux-6.12.118/drivers/i2c/busses/i2c-mt65xx.c'
s=p.read_text()
assert 'q10_mt6890_compat' in s
s=s.replace('#define I2C_DRV_NAME', '#define I2C_DRV_NAME',1)
s=re.sub(r'(#define I2C_DRV_NAME\s+)"[^"]+"',r'\1"q10-i2c-sdk"',s)
start=s.index('static const struct mtk_i2c_compatible q10_mt6890_compat')
end=s.index('};',start)+2
profile=s[start:end].replace('.dma_sync=1,','.dma_sync=1,.apdma_sync=1,')
assert '.apdma_sync=1' in profile
s=s[:start]+profile+s[end:]
needle='\tmtk_i2c_writew(i2c, start_reg, OFFSET_START);'
assert s.count(needle)==1
s=s.replace(needle,'''\t/* MT6890 SDK v2 routes completion to the MCU via +0x40. */
\tif (i2c->dev_comp == &q10_mt6890_compat)
\t\twritew(1, i2c->base + 0x40);
\twmb();
'''+needle)
out=R/'port/sdk3/q10_i2c_sdk.c';out.write_text(s)
print('Q10 SDK v2 MCU IRQ and APDMA sync variant prepared')
