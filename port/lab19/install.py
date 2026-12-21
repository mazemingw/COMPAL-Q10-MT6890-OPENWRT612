from pathlib import Path
import sys
base,k=map(Path,sys.argv[1:])
orig=Path('out/lab18/tree').read_text().strip()
d='drivers/net/q10ppe/'
def replace(s,a,b,n=1):
 assert s.count(a)==n,(a,s.count(a))
 return s.replace(a,b)
def put(f,s):
 p=k/f
 if p.read_text()!=s:p.write_text(s)
for f,a,b in [
 ('include/linux/skbuff.h','\tSKB_EXT_NUM, /* must be last */','#ifdef CONFIG_HW_NAT\n\tSKB_EXT_Q10_PPE,\n#endif\n\tSKB_EXT_NUM, /* must be last */'),
 ('net/core/skbuff.c','static const u8 skb_ext_type_len[] = {','static const u8 skb_ext_type_len[] = {\n#ifdef CONFIG_HW_NAT\n\t[SKB_EXT_Q10_PPE] = SKB_EXT_CHUNKSIZEOF(u8[12]),\n#endif')]:
 put(f,replace((Path(orig)/f).read_text(),a,b))

src=Path(__file__).parent
def sdk(name):return (base/d/name).read_text()
for name in ['tag.h','egress.inc','selftest.inc']:
 putfile=k/d/name
 putfile.write_bytes((src/name).read_bytes())
s=sdk("ra_nat.h")
# The MED interface fits in six bits. Keep the total info block 12 bytes.
s=replace(s,"uint16_t chid:8;\n\tuint16_t IF_IDX:4;","uint16_t chid:6;\n\tuint16_t IF_IDX:6;",4)
put(d+"ra_nat.h",s)
s=sdk("hnat_common.c")
s=replace(s,"int DP_CCMNI0 = MAX_IF_NUM;","int DP_CCMNI0 = 40;")
s=replace(s,"DP_CCMNI0 = 8;","DP_CCMNI0 = 40;")
for i in range(8):
 for v in ['dst_port','dst_port_type']:
  s=s.replace(f'{v}[{8+i}]',f'{v}[{40+i}]')
put(d+'hnat_common.c',s)
s=sdk("ra_nat.c")
s=replace(s,'channel + 8;', 'channel + 40;')
s=replace(s,'int ret;\n\tstruct MED_HNAT_INFO_HOST info;', 'u8 reason;\n\tstruct MED_HNAT_INFO_HOST info;')
i=s.index('if (drop || !skb || !READ_ONCE(qactive)')
j=s.index('\n}',i)
s=s[:i]+"""reason = info.dmad_info1.CRSN;
	if (drop || !skb || !smp_load_acquire(&qactive) || channel >= 8 ||
	    info.dmad_info1.PPE_ENTRY >= FOE_4TB_SIZ - 1) {
		atomic64_inc(&qskip);
		return 1;
	}
	if (reason == HIT_UNBIND_RATE_REACH) {
		if (qpaused()) return 1;
		atomic64_inc(&q19_rate);
	} else if (reason != HIT_BIND_KEEPALIVE_DUP_OLD_HDR &&
		   reason != HIT_BIND_KEEPALIVE_MC_NEW_HDR) return 1;
	if (!q19_attach(skb, info.dmad_info1.PPE_ENTRY, reason, channel))
		atomic64_inc(&q19_nomem);
	else if (reason == HIT_UNBIND_RATE_REACH) atomic64_inc(&q19_tag);
	return 1;"""+s[j:]
put(d+'ra_nat.c',s)
s=(k/d/'q10-edma.inc').read_text()
s=replace(s,'static unsigned long qdeadline;', """#include "tag.h"
static atomic64_t q19_rate, q19_tag, q19_seen, q19_large, q19_nomem, q19_tls, q19_lookup, q19_tuple;
static atomic_t q19_window = ATOMIC_INIT(0);
static unsigned long qdeadline;""")
s=replace(s,'return READ_ONCE(qpause) ||','return atomic_read(&q19_window) >= 4 || READ_ONCE(qpause) ||')
s=replace(s,'/* Confine the experiment to designated client TLS connections. */','/* IPv4 HTTPS only. The window limits newly bound flows, not EDMA returns. */')
s=replace(s,'ntohs(ports[1]) < 52836 || ntohs(ports[1]) > 52855','ntohs(ports[1]) < 1024')
s=replace(s,'orig.src.l3num = NFPROTO_IPV4;',"""if (foe->bfib1.state == UNBIND) atomic64_inc(&q19_tls);
	orig.src.l3num = NFPROTO_IPV4;""")
s=replace(s,'if (!h) return false;', 'if (!h) { atomic64_inc(&q19_lookup); return false; }')
s=replace(s,'nf_ct_put(ct);','if (!ok) atomic64_inc(&q19_tuple);\n\tnf_ct_put(ct);')
s=replace(s,'f->act_dp != 1)', 'f->act_dp != 1 || f->rxif_idx < 40 || f->rxif_idx >= 48)')
put(d+'q10-edma.inc',s)
s=(k/d/'q10-init.inc').read_text()
s=s[:s.index('int q10_lan_egress(')]+'#include "egress.inc"\n\n'+s[s.index('#include "snapshot.inc"'):]
s=replace(s,'lab=7 ', 'lab=19 ')
s=replace(s,'seq_printf(s, "usb_tagged=',r"""seq_printf(s, "rx_rate=%lld rx_tag=%lld bridge_seen=%lld large=%lld tag_failed=%lld tls_checks=%lld ct_lookup=%lld ct_tuple=%lld window=%d\n",
		atomic64_read(&q19_rate), atomic64_read(&q19_tag), atomic64_read(&q19_seen),
		atomic64_read(&q19_large), atomic64_read(&q19_nomem), atomic64_read(&q19_tls),
		atomic64_read(&q19_lookup), atomic64_read(&q19_tuple), atomic_read(&q19_window));
	seq_printf(s, "usb_tagged=""")
s=replace(s,'WRITE_ONCE(qdeadline, jiffies + 90 * HZ);','atomic_set(&q19_window, 0);\n\t\tWRITE_ONCE(qdeadline, jiffies + 90 * HZ);',2)
s=replace(s,'static int __init qinit(void)\n{',"""#include "selftest.inc"
static int __init qinit(void)
{
	if (of_machine_is_compatible("linux,dummy-virt") && q19_test()) return -EINVAL;""")
put(d+'q10-init.inc',s)
