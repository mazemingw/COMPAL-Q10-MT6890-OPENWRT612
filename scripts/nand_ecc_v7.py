"""Apply ECC accounting fixes to the separately generated read-only source."""
import shutil
from prepare_nand_readonly import replace_once, body_span


def apply_ecc_v7(edit, root, destination):
    shutil.copyfile(root / 'port/nand-readonly/q10_ecc_account.h', destination / 'include/internal/q10_ecc_account.h')
    edit('core/nfi/nfiecc.h', lambda s: replace_once(s, 'struct nfiecc_status ecc_status;',
         'struct nfiecc_status ecc_status;\n\tstruct nfiecc_status q10_totals;'))
    edit('core/nfi/nfi_base.h', lambda s: replace_once(s, 'struct nfi_base {',
         'struct nfi_base {\n\tbool q10_page_empty;\n\tbool q10_empty_logged;'))

    def decoder(s):
        s = replace_once(s, '#include "nfiecc.h"', '#include "nfiecc.h"\n#include "q10_ecc_account.h"')
        s = replace_once(s, '\tecc->res = *res;',
            '\tmemset(&ecc->ecc_status, 0, sizeof(ecc->ecc_status));\n'
            '\tmemset(&ecc->q10_totals, 0, sizeof(ecc->q10_totals));\n\tecc->res = *res;')
        s = s.replace('\tstatus->corrected = 0;\n\tstatus->failed = 0;',
            '\tstatus->corrected = 0;\n\tstatus->failed = 0;\n\tstatus->bitflips = 0;', 1)
        start, end = body_span(s, 'nfiecc_decode_status')
        body = s[start:end]
        body = body.replace('\tstatus->corrected = 0;\n\tstatus->failed = 0;\n', '')
        body = replace_once(body, '\t\t\t\tbitflips = 1;',
            '\t\t\t\tbitflips = ecc->caps->err_mask;\n\t\t\t\tq10_ecc_record(status, bitflips, ecc->caps->err_mask);')
        body = replace_once(body, '\t\t\tstatus->failed++;', '\t\t\t/* Recorded once by q10_ecc_record below. */')
        body = replace_once(body, '\t\tstatus->corrected += err;\n\t\tstatus->bitflips = max(status->bitflips, err);',
            '\t\tq10_ecc_record(status, err, ecc->caps->err_mask);')
        body = replace_once(body, '\t\tif ((i % 4) == 0)\n\t\t\tval = readl(regs + NFIECC_DECENUM(i / 4));', '\t\tval = readl(regs + NFIECC_DECENUM(i / 4));')
        s = s[:start] + body + s[end:]
        s = replace_once(s, 'memcpy(args, &ecc->ecc_status, sizeof(struct nfiecc_status));',
            'memcpy(args, &ecc->q10_totals, sizeof(struct nfiecc_status));\n'
            '\t\tmemset(&ecc->q10_totals, 0, sizeof(ecc->q10_totals));')
        return s
    edit('core/nfi/nfiecc.c', decoder)

    def controller(s):
        s = replace_once(s, '#include "nfiecc.h"', '#include "nfiecc.h"\n#include "q10_ecc_account.h"')
        start, end = body_span(s, 'rw_complete')
        body = s[start:end].replace('\tbool is_empty;', '\tbool is_empty;\n\tnb->q10_page_empty = false;')
        body = replace_once(body, '\t\tif (is_empty) {', '\t\tnb->q10_page_empty = is_empty;\n\t\tif (is_empty) {')
        s = s[:start] + body + s[end:]
        start, end = body_span(s, 'nfi_read_sectors')
        body = s[start:end]
        body = replace_once(body, '\tnb->read_status = 0;',
            '\tnb->read_status = 0;\n\tmemset(&nb->ecc->ecc_status, 0, sizeof(nb->ecc->ecc_status));\n'
            '\tmemset(nb->ecc->last_decode_status, 0, sizeof(nb->ecc->last_decode_status));')
        body = replace_once(body, '\tif (nb->read_status == -ENANDREAD)\n\t\treturn -ENANDREAD;\n\n\treturn ret;',
            '\tif (nb->read_status == -ENANDREAD && ret >= 0) ret = -ENANDREAD;\n'
            '\tif (nb->ecc_en) {\n'
            '\t\tif (nb->q10_page_empty && nb->ecc->ecc_status.failed &&\n'
            '\t\t    (ret >= 0 || ret == -ENANDREAD) && !nb->q10_empty_logged) {\n'
            '\t\t\tpr_info("Q10 RO ECC: hardware empty page normalized, raw failed sectors=%u\\n", nb->ecc->ecc_status.failed);\n'
            '\t\t\tnb->q10_empty_logged = true;\n\t\t}\n'
            '\t\tret = q10_ecc_finish(&nb->ecc->ecc_status, nb->q10_page_empty, ret);\n'
            '\t\tq10_ecc_accumulate(&nb->ecc->q10_totals, &nb->ecc->ecc_status);\n'
            '\t}\n\treturn ret;')
        return s[:start] + body + s[end:]
    edit('core/nfi/nfi_base.c', controller)

    def mtd(s):
        start, end = body_span(s, 'nand_read')
        body = s[start:end]
        body = replace_once(body, '\tnandx_get_device(mtd);',
            '\tnandx_get_device(mtd);\n\tnandx_ioctl(NFI_CTRL_ECC_GET_STATUS, &status); /* drain probe/previous operation */')
        body = replace_once(body, '\tif (ret == 0) {\n\t\tnandx_ioctl(NFI_CTRL_ECC_GET_STATUS, &status);\n\t\tmtd->ecc_stats.corrected += status.corrected;\n\t\tmtd->ecc_stats.failed += status.failed;\n\t}',
            '\tnandx_ioctl(NFI_CTRL_ECC_GET_STATUS, &status);\n'
            '\tmtd->ecc_stats.corrected += status.corrected;\n\tmtd->ecc_stats.failed += status.failed;\n'
            '\tif (status.failed && ret >= 0) ret = -EBADMSG;')
        s = s[:start] + body + s[end:]
        start, end = body_span(s, 'nand_read_oob')
        body = s[start:end].replace('\tint ret, i;', '\tint ret, i;\n\tstruct nfiecc_status status;')
        body = replace_once(body, '\tnandx_get_device(mtd);',
            '\tnandx_get_device(mtd);\n\tnandx_ioctl(NFI_CTRL_ECC_GET_STATUS, &status);')
        body = replace_once(body, 'read_oob_end:\n',
            'read_oob_end:\n\tnandx_ioctl(NFI_CTRL_ECC_GET_STATUS, &status);\n'
            '\tmtd->ecc_stats.corrected += status.corrected;\n\tmtd->ecc_stats.failed += status.failed;\n'
            '\tif (status.failed && ret >= 0) ret = -EBADMSG;\n')
        return s[:start] + body + s[end:]
    edit('driver/kernel/driver.c', mtd)
