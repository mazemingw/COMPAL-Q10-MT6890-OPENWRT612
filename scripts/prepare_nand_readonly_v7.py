"""Prepare a separate, permanently read-only NANDX compile target.

Never edits the reference SDK, another kernel target, or the running CPE.
"""
import argparse
import difflib
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'reference/fg360-sdk-nand/drivers/mtd'


def body_span(text, name):
    matches = list(re.finditer(r'\b' + re.escape(name) + r'\s*\([^;{}]*\)\s*\{', text))
    if len(matches) != 1:
        raise ValueError(f'{name}: expected one definition, found {len(matches)}')
    start = matches[0].end()
    # Ignore braces inside comments and strings when locating the function end.
    tokens = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]', re.S)
    depth = 1
    for token in tokens.finditer(text, start):
        if token[0] == '{':
            depth += 1
        elif token[0] == '}':
            depth -= 1
            if not depth:
                return start, token.start()
    raise ValueError(f'{name}: unterminated function')


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one replacement: {old[:100]!r}, found {text.count(old)}')
    return text.replace(old, new, 1)


def prepare(destination, output):
    destination = destination.resolve()
    if destination == SOURCE.resolve() or SOURCE.resolve() in destination.parents:
        raise ValueError('Must not edit reference sources')
    destination.mkdir(parents=True, exist_ok=True)
    originals = {}
    for source in (SOURCE / 'nandx').rglob('*'):
        if source.is_file():
            relative = source.relative_to(SOURCE / 'nandx')
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            # Normalize text line endings for Linux Kbuild.
            text = source.read_text(encoding='utf-8')
            target.write_text(text, encoding='utf-8', newline='\n')
            originals[relative.as_posix()] = text
    guards = []

    def edit(relative, transform):
        p = destination / relative
        p.write_text(transform(p.read_text()), encoding='utf-8', newline='\n')

    def deny(relative, names, status=False):
        def transform(text):
            for name in names:
                start, end = body_span(text, name)
                body = '\n\t/* Q10: permanently disabled; no writable module parameter. */\n'
                if status:
                    body += '\tint i;\n\tfor (i = 0; i < count; i++)\n\t\tops[i].status = -EROFS;\n'
                body += '\treturn -EROFS;\n'
                text = text[:start] + body + text[end:]
                guards.append({'file': relative, 'function': name})
            return text
        edit(relative, transform)

    def remove_function(text, name):
        _, end = body_span(text, name)
        definition = re.search(r'\b' + re.escape(name) + r'\s*\([^;{}]*\)\s*\{', text)
        line = text.rfind('\n', 0, definition.start()) + 1
        return text[:line] + text[end + 1:]

    deny('core/core_io.c', ['nandx_write', 'nandx_write_raw_pages', 'nandx_erase'])
    deny('core/nand_chip.c', ['nand_chip_write_page', 'nand_chip_erase_block'], True)
    deny('core/nand_base.c', ['nand_base_program_data', 'nand_base_program_page',
                             'nand_base_program_cache', 'nand_base_erase_block'])
    deny('core/nand/nand_spi.c', ['nand_spi_program_data', 'nand_spi_program_page', 'nand_spi_erase_block'])
    deny('core/nand/nand_slc.c', ['nand_slc_program_multi', 'nand_slc_erase_multi'])
    deny('driver/kernel/driver.c', ['nand_write', 'nand_write_oob', 'nand_erase', 'nand_mark_bad'])
    edit('core/core_io.c', lambda s: remove_function(s, 'write_pages'))

    # The last gate is below all SLC program/erase implementations.
    def command_gate(text):
        start, _ = body_span(text, 'nfi_send_cmd')
        # Insert after local declarations, before the first debug statement.
        at = text.index('\tpr_debug(', start)
        return text[:at] + '''\t/* Q10 parallel ONFI read/reset/volatile-feature commands only. */
\tif (!q10_nand_command_allowed(cmd))
\t\treturn -EROFS;

''' + text[at:]
    edit('core/nfi/nfi_base.c', command_gate)
    shutil.copyfile(ROOT / 'port/nand-readonly/q10_readonly.h', destination / 'include/internal/q10_readonly.h')
    edit('include/internal/nandx_util.h', lambda s: s.replace(
        'typedef unsigned char u8;\ntypedef unsigned short u16;\ntypedef unsigned int u32;\ntypedef unsigned long long u64;',
        '#include <linux/types.h>\n#include <linux/interrupt.h>\n#include "q10_readonly.h"'))

    # Fix the Linux IRQ ABI instead of casting a one-argument callback.
    for relative, name in [('core/nfi/nfi_base.c', 'nfi_irq_handler'), ('core/nfi/nfiecc.c', 'nfiecc_irq_handler')]:
        edit(relative, lambda s, n=name: replace_once(s, 'static int ' + n + '(void *data)',
                                                      'static irqreturn_t ' + n + '(int irq, void *data)').replace(
                                                      'NAND_IRQ_NONE', 'IRQ_NONE').replace('NAND_IRQ_HANDLED', 'IRQ_HANDLED'))
    def os_port(s):
        s = replace_once(s, '#include <linux/compiler-gcc.h>', '#include <linux/compiler.h>\n#include <linux/vmalloc.h>\n#include <linux/math64.h>')
        s = replace_once(s, 'void *irq_handler, char *name, void *data)', 'irq_handler_t irq_handler, char *name, void *data)')
        s = replace_once(s, '(irq_handler_t)irq_handler', 'irq_handler')
        s = replace_once(s, 'ktime_get_ns() >> 10', 'div_u64(ktime_get_ns(), NSEC_PER_USEC)')
        s = replace_once(s, 'static inline int nandx_irq_unregister(int irq)\n{\n\treturn 0;\n}',
            'static inline int nandx_irq_unregister(void *dev, int irq, void *data)\n{\n\tdevm_free_irq(dev, irq, data);\n\treturn 0;\n}')
        s = s.replace('static inline u32 nandx_dma_map', 'static inline dma_addr_t nandx_dma_map')
        s = s.replace('void *buf, void *addr,', 'void *buf, dma_addr_t addr,')
        s = s.replace('dma_unmap_single(dev, (dma_addr_t)addr,', 'dma_unmap_single(dev, addr,')
        return s
    edit('include/kernel/nandx_os.h', os_port)
    edit('include/internal/nandx_util.h', lambda s: s.replace('#include "nandx_os.h"',
         '#include "nandx_os.h"\nint mtk_nfc_check_worn_bad_test(void);'))
    def nfi_port(s):
        s = s.replace('void *dma_addr;', 'dma_addr_t dma_addr;')
        s = s.replace('(void *)(unsigned long)nandx_dma_map(', 'nandx_dma_map(')
        s = replace_once(s, 'writel((unsigned long)dma_addr, (void *)regs + NFI_STRADDR);',
            'if (dma_mapping_error(nb->res.dev, dma_addr))\n\t\t\treturn -EIO;\n\n\t\twritel(lower_32_bits(dma_addr), regs + NFI_STRADDR);')
        s = s.replace('int nfi_write_page(', 'static int nfi_write_page(')
        s = s.replace('nandx_irq_unregister(nb->res.nfi_irq_id);',
                      'writel(0, nb->res.nfi_regs + NFI_INTR_EN);\n\tnandx_irq_unregister(nb->res.dev, nb->res.nfi_irq_id, nfi);')
        s = replace_once(s, 'error:\n\tmem_free(nb);',
            'error:\n\tif (nb->ecc)\n\t\tnfiecc_exit(nb->ecc);\n\tmem_free(nb);')
        return s
    edit('core/nfi/nfi_base.c', nfi_port)
    edit('core/nfi/nfi_base.h', lambda s: replace_once(s, 'void *dma_addr;', 'dma_addr_t dma_addr;'))
    def ecc_port(s):
        s = s.replace('writel(~ECC_OP_EN,', 'writel(0,')
        s = replace_once(s, 'ret = nfiecc_hw_init(ecc);\n\tif (ret)\n\t\tgoto error;',
            'ret = nfiecc_hw_init(ecc);\n\tif (ret) {\n\t\tnandx_irq_unregister(res->dev, res->irq_id, ecc);\n\t\tgoto error;\n\t}')
        s = s.replace('nandx_irq_unregister(ecc->res.irq_id);',
            'writel(0, ecc->res.regs + NFIECC_ENCIRQEN);\n\twritel(0, ecc->res.regs + NFIECC_DECIRQEN);\n\tnandx_irq_unregister(ecc->res.dev, ecc->res.irq_id, ecc);')
        return s
    edit('core/nfi/nfiecc.c', ecc_port)
    edit('core/nand/nand_spi.c', lambda s: s.replace('int nand_chip_spi_resume(', 'static int nand_chip_spi_resume('))
    edit('core/core_io.c', lambda s: replace_once(s, 'mem_free(g_nandx);\n}', 'mem_free(g_nandx);\n\tg_nandx = NULL;\n}'))

    # MTD and platform API changes are made explicitly, without warning suppression.
    def driver_port(s):
        s = replace_once(s, 'mtd->flags = MTD_CAP_NANDFLASH;',
                         'mtd->flags = MTD_CAP_NANDFLASH & ~MTD_WRITEABLE;')
        s = s.replace('"pmtpart"', '"q10-pmt-ro"')
        s = replace_once(s, '"mediatek,mt6880-nfc"', '"q10,mt6880-nfc-ro"')
        s = replace_once(s, 'MODULE_DEVICE_TABLE(of, mtk_nfc_id_table);',
                         'MODULE_DEVICE_TABLE(of, ic_of_match);')
        s = replace_once(s, 'static int nand_remove(struct platform_device *pdev)',
                         'static void nand_remove(struct platform_device *pdev)')
        start, end = body_span(s, 'nand_remove')
        s = s[:start] + s[start:end].replace('\n\treturn 0;\n', '\n') + s[end:]
        before = '\tmutex_init(&nfc->lock);'
        gate = '''\t/* Only the independently captured Q10 geometry is accepted. */
\tif ((nfc->info.ids & 0xffffffffffULL) != 0x201681a3adULL ||
\t    nfc->info.total_size != 0x40000000ULL ||
\t    nfc->info.page_size != 4096 || nfc->info.block_size != 262144 ||
\t    nfc->info.oob_size != 64 || nfc->info.ecc_strength != 12 ||
\t    nfc->info.sector_size != 512) {
\t\tdev_err(&pdev->dev, "Q10 read-only geometry mismatch; refusing probe\\n");
\t\tret = -ENODEV;
\t\tgoto release_mtd;
\t}

'''
        s = replace_once(s, before, gate + before)
        return s
    edit('driver/kernel/driver.c', driver_port)
    def driver_lifetime_port(s):
        start, end = body_span(s, 'nandx_enable_clk')
        s = s[:start] + '''
\tint ret;
\tret = clk_prepare_enable(clk->dma_cg);
\tif (ret) return ret;
\tret = clk_prepare_enable(clk->nfi_cg);
\tif (ret) goto dma_off;
\tret = clk_prepare_enable(clk->nfi_clk_sel);
\tif (ret) goto nfi_off;
\tret = clk_set_parent(clk->nfi_clk_sel, clk->nfi_clk_parent);
\tclk_disable_unprepare(clk->nfi_clk_sel);
\tif (!ret) return 0;
nfi_off:
\tclk_disable_unprepare(clk->nfi_cg);
dma_off:
\tclk_disable_unprepare(clk->dma_cg);
\treturn ret;
''' + s[end:]
        s = s.replace('static u8 *nandx_write_buffer, *nandx_read_buffer;', 'static u8 *nandx_read_buffer;')
        for line in ['static u32 oob_counter;\n', 'static loff_t oob_page[MAX_OOB_KEEP];\n', 'static u8 oob_buf[OOB_SIZE];\n']:
            s = replace_once(s, line, '')
        s = remove_function(s, 'nand_copy_to_oob')
        for name, kind in [('nand_read_oob', 'int'), ('nand_write_oob', 'int'), ('nand_is_bad', 'int'),
                           ('nand_mark_bad', 'int'), ('nand_sync', 'void')]:
            s = replace_once(s, '\n' + kind + ' ' + name + '(', '\nstatic ' + kind + ' ' + name + '(')
        s = replace_once(s, 'static const char *const part_types[] = {"q10-pmt-ro", "ofpart", NULL};',
            'extern int q10_pmt_readonly_parse(struct mtd_info *, const struct mtd_partition **);\n'
            'extern void q10_pmt_readonly_free(const struct mtd_partition *);')
        s = replace_once(s, 'struct nandx_nfc {', 'struct nandx_nfc {\n\tconst struct mtd_partition *parts;\n\tbool registered;\n\tbool core_initialized;')
        # Keep clocks on while this diagnostic driver is bound, with no runtime PM.
        for name, body in [('nandx_get_device', '\n\tstruct nandx_nfc *nfc = mtd->priv;\n\tmutex_lock(&nfc->lock);\n'),
                           ('nandx_release_device', '\n\tstruct nandx_nfc *nfc = mtd->priv;\n\tmutex_unlock(&nfc->lock);\n')]:
            start, end = body_span(s, name)
            s = s[:start] + body + s[end:]
        s = replace_once(s, '\t/*if (!IS_ERR(nfc->pinctrl)', '\tnfc->core_initialized = true;\n\n\t/*if (!IS_ERR(nfc->pinctrl)')
        s = replace_once(s, 'ret = mtd_device_parse_register(mtd, part_types, NULL, NULL, 0);',
            'ret = q10_pmt_readonly_parse(mtd, &nfc->parts);\n'
            '\tif (ret != 46) {\n\t\tret = ret < 0 ? ret : -EINVAL;\n\t\tgoto release_mtd;\n\t}\n'
            '\tret = mtd_device_register(mtd, nfc->parts, ret);')
        s = replace_once(s, '\t\tmtd_device_unregister(mtd);\n\t\tgoto release_mtd;', '\t\tgoto release_mtd;')
        s = replace_once(s, '\tget_bbt_goodblocks_num(&nfc->info);', '\tnfc->registered = true;\n\tget_bbt_goodblocks_num(&nfc->info);')
        s = re.sub(r'\tpm_runtime_set_active\(&pdev->dev\);.*?\tpm_runtime_enable\(&pdev->dev\);',
                   '\t/* Diagnostic: clocks stay enabled; no runtime suspend. */', s, count=1, flags=re.S)
        s = replace_once(s, 'release_mtd:\n\tmem_free(mtd);',
            'release_mtd:\n\tif (nfc->registered)\n\t\tmtd_device_unregister(mtd);\n'
            '\tq10_pmt_readonly_free(nfc->parts);\n\tq10_bbt_release();\n\tmem_free(mtd);')
        s = replace_once(s, 'disable_clk:\n\tpm_runtime_disable(&pdev->dev);',
                         'disable_clk:\n\tif (nfc->core_initialized)\n\t\tnandx_exit();')
        start, end = body_span(s, 'nand_remove')
        s = s[:start] + '''
\tstruct mtd_info *mtd = platform_get_drvdata(pdev);
\tstruct nandx_nfc *nfc = mtd->priv;
\tsysfs_remove_group(&pdev->dev.kobj, &mtk_nand_attr_group);
\tmtd_device_unregister(mtd);
\tq10_pmt_readonly_free(nfc->parts);
\tq10_bbt_release();
\tnandx_exit();
\tnandx_disable_clk(&nfc->clk);
\tkfree(nandx_read_buffer);
\tnandx_read_buffer = NULL;
\tmem_free(nfc->res);
\tmem_free(nfc);
\tmem_free(mtd);
''' + s[end:]
        s = replace_once(s, 'u32 nfi_irq, ecc_irq;', 'int nfi_irq, ecc_irq;')
        old = ('\tnfi_base = of_iomap(dev->of_node, 0);\n\tecc_base = of_iomap(dev->of_node, 1);\n'
               '\tnfi_irq = irq_of_parse_and_map(dev->of_node, 0);\n\tecc_irq = irq_of_parse_and_map(dev->of_node, 1);')
        s = replace_once(s, old, '''\tnfi_base = devm_platform_ioremap_resource(pdev, 0);
\tif (IS_ERR(nfi_base)) { ret = PTR_ERR(nfi_base); goto freeres; }
\tecc_base = devm_platform_ioremap_resource(pdev, 1);
\tif (IS_ERR(ecc_base)) { ret = PTR_ERR(ecc_base); goto freeres; }
\tnfi_irq = platform_get_irq(pdev, 0);
\tif (nfi_irq < 0) { ret = nfi_irq; goto freeres; }
\tecc_irq = platform_get_irq(pdev, 1);
\tif (ecc_irq < 0) { ret = ecc_irq; goto freeres; }''')
        s = re.sub(r'\tnfc->pinctrl = devm_pinctrl_get\(dev\);\s*nfc->pins_drive_high = pinctrl_lookup_state\(nfc->pinctrl,\s*"state_drive_high"\);',
            '\tnfc->pinctrl = devm_pinctrl_get_select_default(dev);\n'
            '\tif (IS_ERR(nfc->pinctrl)) { ret = PTR_ERR(nfc->pinctrl); goto freeres; }', s, count=1)
        s = s.replace('snprintf(buf, 8, "%llx\\n", nfc->info.ids)', 'sysfs_emit(buf, "%llx\\n", nfc->info.ids)')
        s = s.replace('"mtk-nand"', '"q10-nandx-ro"')
        s = s.replace('"MTK Nand Flash Controller Driver"', '"Q10 NANDX permanently read-only compile target"')
        return s
    edit('driver/kernel/driver.c', driver_lifetime_port)
    shutil.copyfile(ROOT / 'port/nand-readonly/bbt_readonly.c', destination / 'driver/bbt/bbt.c')
    edit('include/internal/bbt.h', lambda s: replace_once(s, 'int scan_bbt(struct nandx_info *nand);',
         'int scan_bbt(struct nandx_info *nand);\nvoid q10_bbt_release(void);'))

    # A separate parser avoids copying the SDK's global MTD skip-last change.
    pmt = (SOURCE / 'pmtpart.c').read_text()
    pmt = pmt.replace('#include <asm/div64.h>', '#include <asm/div64.h>\n#include <linux/unaligned.h>')
    pmt = pmt.replace('(*(uint32_t *)(buf))', 'get_unaligned_le32(buf)')
    pmt = pmt.replace('loff_t pmt_start_addr = (loff_t)master->size - 6 * (loff_t)master->erasesize;',
                      'u64 pmt_start_addr = master->size - 6ULL * master->erasesize;')
    pmt = pmt.replace('unsigned char name[MAX_PARTITION_NAME_LEN]', 'char name[MAX_PARTITION_NAME_LEN]')
    pmt = pmt.replace('"pmtpart"', '"q10-pmt-ro"')
    marker = '\tparts = kcalloc(max_partition_count,'
    gate = '''\t/* Never register the scatter's encoded reserved PMT entry. */
\tif (max_partition_count != 47 ||
\t    strnlen(pt[46].name, MAX_PARTITION_NAME_LEN) != 3 ||
\t    memcmp(pt[46].name, "pmt", 3) || pt[46].size != 0x80000) {
\t\terr = -EINVAL;
\t\tgoto freebuf;
\t}
\tmax_partition_count = 46;
\tfor (i = 0; i < max_partition_count; i++) {
\t\tif (!strnlen(pt[i].name, MAX_PARTITION_NAME_LEN) ||
\t\t    strnlen(pt[i].name, MAX_PARTITION_NAME_LEN) == MAX_PARTITION_NAME_LEN ||
\t\t    !pt[i].size || pt[i].offset >= pmt_start_addr ||
\t\t    pt[i].size > pmt_start_addr - pt[i].offset ||
\t\t    pt[i].offset % master->erasesize || pt[i].size % master->erasesize ||
\t\t    pt[i].offset != (i ? pt[i-1].offset + pt[i-1].size : 0)) {
\t\t\terr = -EINVAL;
\t\t\tgoto freebuf;
\t\t}
\t}
\tif (pt[45].offset + pt[45].size != pmt_start_addr) {
\t\terr = -EINVAL;
\t\tgoto freebuf;
\t}

'''
    pmt = replace_once(pmt, marker, gate + marker)
    pmt = pmt.replace('strlen(pt[i].name)', 'strnlen(pt[i].name, MAX_PARTITION_NAME_LEN)')
    pmt = pmt.replace('parsedone:\n', '')
    pmt = pmt.replace('freebuf:\n\tkfree(buf);\n\treturn 0;', 'freebuf:\n\tkfree(buf);\n\treturn err < 0 ? err : -EINVAL;')
    pmt = pmt.replace('if (parts == NULL)\n\t\tgoto freebuf;', 'if (parts == NULL) {\n\t\terr = -ENOMEM;\n\t\tgoto freebuf;\n\t}')
    pmt = replace_once(pmt, '\tbuf = kzalloc(pmt_size, GFP_KERNEL);',
        '\t(void)data;\n\tif (master->size != 0x40000000ULL || master->erasesize != 262144 || master->writesize != 4096)\n\t\treturn -ENODEV;\n\n\tbuf = kzalloc(pmt_size, GFP_KERNEL);')
    error_prefix = 'if (err < 0) {\n\t\t\tdev_err(&master->dev,\n\t\t\t\t"PMT: read PMT block %d fail\\n", i);'
    for expected in ['sizeof(pmt)', 'pmt_size']:
        if error_prefix not in pmt:
            raise ValueError('PMT short-read guard location missing')
        pmt = pmt.replace(error_prefix,
            'if (err < 0 || bytes_read != ' + expected + ') {\n\t\t\tif (!err) err = -EIO;\n\t\t\tdev_err(&master->dev,\n\t\t\t\t"PMT: read PMT block %d fail\\n", i);', 1)
    # Name allocation must also fail closed, without partial/NULL-name exports.
    pmt = pmt.replace('static void pmt_add_part(', 'static int pmt_add_part(')
    pmt = replace_once(pmt, '\tpart->name = kstrdup_const(name, GFP_KERNEL);',
                       '\tpart->name = kstrdup_const(name, GFP_KERNEL);\n\tif (!part->name) return -ENOMEM;')
    pmt = replace_once(pmt, '\tpart->size = size;\n}', '\tpart->size = size;\n\treturn 0;\n}')
    pmt = replace_once(pmt, '\t\tpmt_add_part(&parts[i], pt[i].name,\n\t\t\t\tpt[i].offset, 0, pt[i].size);',
        '\t\terr = pmt_add_part(&parts[i], pt[i].name,\n\t\t\t\tpt[i].offset, 0, pt[i].size);\n'
        '\t\tif (err) {\n\t\t\twhile (i--) kfree_const(parts[i].name);\n\t\t\tkfree(parts);\n\t\t\tgoto freebuf;\n\t\t}')
    pmt += '''
int q10_pmt_readonly_parse(struct mtd_info *master, const struct mtd_partition **parts);
void q10_pmt_readonly_free(const struct mtd_partition *parts);

int q10_pmt_readonly_parse(struct mtd_info *master, const struct mtd_partition **parts)
{
    return pmt_parse(master, parts, NULL);
}
EXPORT_SYMBOL_GPL(q10_pmt_readonly_parse);

void q10_pmt_readonly_free(const struct mtd_partition *parts)
{
    int i;
    if (!parts) return;
    for (i = 0; i < 46; i++) kfree_const(parts[i].name);
    kfree(parts);
}
EXPORT_SYMBOL_GPL(q10_pmt_readonly_free);
'''
    (destination / 'q10_pmt_ro.c').write_text(pmt, encoding='utf-8', newline='\n')
    sources = json.loads((ROOT / 'evidence/nand-research/source-audit.json').read_text())['active_nandx_build_sources']
    make = 'obj-m += q10_nandx_ro.o\nobj-m += q10_pmt_ro.o\n'
    make += 'q10_nandx_ro-y := ' + ' '.join(x[:-2] + '.o' for x in sources) + '\n'
    make += 'ccflags-y += -I$(src)/include/internal -I$(src)/include/kernel -I$(src)/include/platform/mt6880\n'
    (destination / 'Makefile').write_text(make, newline='\n')
    output.mkdir(parents=True, exist_ok=True)

    # V6: preserve the actual CS0 READ-ID result through base -> chip -> core.
    edit('core/nand_base.h', lambda s: replace_once(s, 'struct nand_base {',
        'struct nand_base {\n\tu64 q10_detected_id;'))
    edit('core/nand_chip.h', lambda s: replace_once(s, 'struct nand_chip {',
        'struct nand_chip {\n\tu64 q10_detected_id;'))
    def id_capture(s):
        s = replace_once(s, '\tnand->select_device(nand, cs);\n\tnand->reset(nand);\n\tnand->read_id(nand, id, MAX_ID_NUM);',
            '\tint ret, i;\n\tif (cs == 0) nand->q10_detected_id = 0;\n'
            '\tret = nand->select_device(nand, cs);\n\tif (ret < 0) return ret;\n'
            '\tret = nand->reset(nand);\n\tif (ret < 0) return ret;\n'
            '\tret = nand->read_id(nand, id, MAX_ID_NUM);\n\tif (ret < 0) return ret;\n'
            '\tif (cs == 0)\n\t\tfor (i = 0; i < 5; i++)\n'
            '\t\t\tnand->q10_detected_id |= (u64)id[i] << (i * 8);')
        s = replace_once(s, '\tread_device_id(nand, 0, id);',
            '\t{\n\t\tint ret = read_device_id(nand, 0, id);\n\t\tif (ret < 0) return ret;\n\t}')
        return s
    edit('core/nand_device.c', id_capture)
    edit('core/nand_chip.c', lambda s: replace_once(s,
        '\tchip->plane_num = nand->dev->plane_num;',
        '\tchip->q10_detected_id = nand->q10_detected_id;\n\tchip->plane_num = nand->dev->plane_num;'))
    edit('core/core_io.c', lambda s: replace_once(s,
        '\tnandx->info.max_io_count = nandx->ops_len;',
        '\tnandx->info.ids = chip->q10_detected_id;\n\tnandx->info.max_io_count = nandx->ops_len;'))
    edit('driver/kernel/driver.c', lambda s: replace_once(s,
        '\t/* Only the independently captured Q10 geometry is accepted. */',
        '\tdev_info(&pdev->dev, "Q10 NAND geometry: id=%llx total=%llu page=%u block=%u oob=%u ecc=%u sector=%u parity=%u fdm=%u/%u\\n",\n'
        '\t\tnfc->info.ids, nfc->info.total_size, nfc->info.page_size, nfc->info.block_size,\n'
        '\t\tnfc->info.oob_size, nfc->info.ecc_strength, nfc->info.sector_size,\n'
        '\t\tnfc->info.page_parity_size, nfc->info.fdm_reg_size, nfc->info.fdm_ecc_size);\n'
        '\t/* Only the independently captured Q10 geometry is accepted. */'))

    from nand_ecc_v7 import apply_ecc_v7
    apply_ecc_v7(edit, ROOT, destination)

    patch = []
    for relative, original in originals.items():
        prepared = (destination / relative).read_text()
        if original != prepared:
            patch.extend(difflib.unified_diff(original.splitlines(True), prepared.splitlines(True),
                                             fromfile='a/' + relative, tofile='b/' + relative))
    patch.extend(difflib.unified_diff((SOURCE / 'pmtpart.c').read_text().splitlines(True),
                                     pmt.splitlines(True), fromfile='a/pmtpart.c', tofile='b/q10_pmt_ro.c'))
    (output / 'nandx-readonly.patch').write_text(''.join(patch), newline='\n')
    inputs = set(originals) | {'include/internal/q10_ecc_account.h', 'Makefile', 'q10_pmt_ro.c', 'include/internal/q10_readonly.h'}
    manifest = {'write_guards': guards, 'compatible': 'q10,mt6880-nfc-ro',
                'hardware_loaded': False, 'flash_image_generated': False,
                'files': {name: hashlib.sha256((destination / name).read_bytes()).hexdigest()
                          for name in sorted(inputs)}}
    (output / 'prepared.json').write_text(json.dumps(manifest, indent=2) + '\n', newline='\n')
    print(f'Prepared {len(sources)} sources, {len(guards)} permanent write guards in {destination}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    prepare(args.destination, args.output)
