"""Fault-inject the actual prepared PCIe clock function, with ASan/UBSan."""
from pathlib import Path
import sys, subprocess, tempfile, json
from prepare_nand_readonly import body_span
kernel,out=map(Path,sys.argv[1:3])
s=(kernel/'drivers/pci/controller/pcie-mediatek-gen3.c').read_text();a,b=body_span(s,'mtk_pcie_clk_init')
function='static int mtk_pcie_clk_init(struct mtk_pcie_port *port)\n{'+s[a:b]+'}\n'
mock=r'''
#include <stdlib.h>
#include <stdint.h>
#include <assert.h>
#include <errno.h>
struct device_node {int dummy;}; struct device {struct device_node *of_node;};
struct clk {int refs,on,id;};
struct mtk_pcie_port {struct device *dev; int num_clks; struct clk **clks;};
static struct clk clocks[8]; static int count, getfail, enablefail, allocfail;
#define GFP_KERNEL 0
#define IS_ERR(p) ((intptr_t)(p)<0)
#define PTR_ERR(p) ((int)(intptr_t)(p))
static int of_clk_get_parent_count(struct device_node *n) {(void)n;return count;}
static void *devm_kcalloc(struct device *d,size_t n,size_t sz,int flags) {(void)d;(void)flags;return allocfail?NULL:calloc(n,sz);}
static struct clk *of_clk_get(struct device_node *n,int i) {(void)n;if(i==getfail)return (void *)(intptr_t)-EIO;clocks[i].refs++;return &clocks[i];}
static int clk_prepare_enable(struct clk *c) {if(c->id==enablefail)return -EIO;c->on++;return 0;}
static void clk_disable_unprepare(struct clk *c) {assert(c->on>0);c->on--;}
static void clk_put(struct clk *c) {assert(c->refs>0);c->refs--;}
'''
main=r'''
int main(void) {
 struct device_node n;struct device dev={&n};int cases=0;
 for(count=-1;count<=8;count++)for(getfail=-1;getfail<count;getfail++)for(enablefail=-1;enablefail<count;enablefail++)for(allocfail=0;allocfail<2;allocfail++) {
  struct mtk_pcie_port p={.dev=&dev};for(int i=0;i<8;i++)clocks[i]=(struct clk){.id=i};
  int r=mtk_pcie_clk_init(&p);int ok=count>0 && !allocfail && getfail<0 && enablefail<0;
  assert((r==0)==ok);
  if(ok)for(int i=0;i<count;i++){assert(clocks[i].on==1 && clocks[i].refs==1);clk_disable_unprepare(p.clks[i]);clk_put(p.clks[i]);}
  else assert(p.num_clks==0);
  for(int i=0;i<8;i++)assert(!clocks[i].on && !clocks[i].refs);
  free(p.clks);cases++;
 }
 assert(cases>100);return 0;
}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'test.c').write_text(mock+function+main)
 subprocess.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p/'test.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
out.write_text(json.dumps({'passed':True,'actual_prepared_function':True,'clock_counts_tested':'0..8', 'allocation_get_enable_failures_injected':True,'balanced_references_and_enables':True,'address_sanitizer':True,'undefined_sanitizer':True},indent=2)+'\n')
print('Q10_PCIE_CLOCK_HOST_TEST_PASS')
