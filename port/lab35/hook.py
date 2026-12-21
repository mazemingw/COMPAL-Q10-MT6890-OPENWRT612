from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])
x=p.read_text()
old='\tif (test_and_set_bit(IPS_OFFLOAD_BIT, &ct->status))'
prev='\tif (q10_ppe_defer(ct, nft_in(pkt), nft_out(pkt), tcph))'
declaration_prev='extern bool q10_ppe_defer(struct nf_conn *, const struct net_device *, const struct net_device *, const struct tcphdr *);\n\n'
guard='\t/* Lab32: never let flow offload skip policy routing or proxy marks. */\n\tif (READ_ONCE(pkt->skb->mark) || READ_ONCE(ct->mark))\n\t\tgoto out;\n'
new=prev.replace('tcph))','tcph, pkt->skb->len))')
declaration=declaration_prev.replace('tcphdr *);','tcphdr *, unsigned int);')
x=x.replace(guard,'')
if prev in x:x=x.replace(prev,old).replace(declaration_prev,'')
if new in x:
 x=x.replace(new,old).replace(declaration,'')
assert hashlib.sha256(x.encode()).hexdigest()=='aff739e58b036e0a30e17a3fa1af170c33d3600ba0abd704bfa4b279a7c8f774'
assert x.count(old)==1
p.write_text(x.replace('struct nft_flow_offload {',declaration+'struct nft_flow_offload {').replace(old,guard+new))
