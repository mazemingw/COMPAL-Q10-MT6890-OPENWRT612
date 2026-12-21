from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])
x=p.read_text()
old='\tif (test_and_set_bit(IPS_OFFLOAD_BIT, &ct->status))'
new='\tif (q10_ppe_defer(ct, nft_in(pkt), nft_out(pkt), tcph))'
declaration='extern bool q10_ppe_defer(struct nf_conn *, const struct net_device *, const struct net_device *, const struct tcphdr *);\n\n'
if new in x:
 x=x.replace(new,old).replace(declaration,'')
assert hashlib.sha256(x.encode()).hexdigest()=='aff739e58b036e0a30e17a3fa1af170c33d3600ba0abd704bfa4b279a7c8f774'
assert x.count(old)==1
p.write_text(x.replace('struct nft_flow_offload {',declaration+'struct nft_flow_offload {').replace(old,new))
