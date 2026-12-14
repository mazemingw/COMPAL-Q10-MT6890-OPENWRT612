# Q10 MODEM2 — 2026-12-12

Status: MODEM2 booted on Q10; the MD1 ACK fix completed both power transitions,
modem state 4 (Ready) and SIM COMPLETE_READY were observed over pinned SSH.
Radio-on then caused SERDES assert `drv_serdes_l1p5.c:469`; the exception dump
path also hit an AP MMIO alignment Oops. The modem currently remains in state 5.
All 136 protected RAM file hashes still match. A read-only PMIF snapshot verified
PMIC 3030 and eight missing source-verified LP bindings. MODEM3 is being prepared.
Cellular registration and Internet access have **not** been demonstrated.

## MODEM1 findings

The user-provided `Q10-radio-V2.log` shows Linux 6.12.118 MODEM1 booting and
registering CCCI/CCMNI. Subsequent SSH tests accepted the 48-byte LK handover,
verified all 425 RAM payload files and all 136 protected calibration/identity
files, completed `nvram_daemon`, and started `ccci_fsd` / `ccci_mdinit`.
The modem remained in state 2 and reported `MD_BOOT_HS1_FAIL`.

A fixed-address read-only diagnostic module observed MD1 PWR_CON `0x9`,
primary PWR_STATUS bit 0 clear, and secondary PWR_STATUS bit 0 still set.
The MODEM1 helper incorrectly required both status registers to acknowledge
MD1 power-off. Its timeout left the generic power-domain state inconsistent
with the hardware, so the subsequent resume skipped the power-on callback.
The pinned vendor MD1 sequence polls only the primary status register.

MODEM2 follows that MD1-specific primary ACK rule and logs completed on/off
transitions. PCIe domains retain their existing implementation. PMIC/DVFS
remain at the previously reviewed scope; further hardware testing is needed.

## Concrete artifact

Load `C:\q10-openwrt-modem2-20261212\flash-diagnostic-boot-a.xml` in SP Flash
Tool: **Download Only, boot_a only**. The user performs flashing and records
TTL at 921600 / 8N1 / no flow control, with the original battery connected.

Candidate: `boot-q10-openwrt-modem2-signed.img`, 33,554,432 bytes.
SHA-256: `6b029aaca0535df2385a7d3db3ac64fccfbd74808e7d4f90365d42bb4904c1a9`.
Kernel: `6.12.118-q10-openwrt-modem2`.
Image SHA-256: `445bf88f5125dfcaaf6145b469cdb7ad6d585e1ce98ed9c73266d5f84fe02580`.

After boot, run separately: `uname -r`, `passwd` (set the agreed test password),
`q10-usb-up`, `q10-modem-probe`. USB management remains `192.168.77.1`.
The package includes the byte-exact original boot restore image. No A/B
automatic fallback is assumed. No flash action is performed by build tools.

## Validation and continuation

The actual MD power helper and LK tag reader passed ASan/UBSan fault and bounds
tests, including secondary ACK remaining high across power cycles. USB guard,
LK devinfo and PCIe clock cleanup tests passed. Both QEMU execution tests passed
(normal and the proven Q10 load alignment); 2,484 artifact checks and 23
independent signature/partition checks passed. QEMU does not validate MT6890
modem hardware. Compiled sources and reports are in `out/openwrt-modem2/`.

`scripts/stage_modem_ram.py` prepares the private original Q10 programs and
device-specific backup data in `/tmp/q10-cell`. It requires a pinned SSH key,
checks the immutable payload hash and all copied files, exposes only an explicit
character-device allowlist, and checks the protected data before startup.
The optional `--start` starts NVRAM, FSD and MD init once, then waits for state 4.
The chroot's `/dev/block/*` paths are regular RAM files, never real storage.
The copied UBIFS trees are committed data; journal replay was not performed.
The private payload must not be published or copied to a different device.

Previous Wi-Fi evidence: both APs connected and served LuCI; 5 GHz reached
80 MHz on channel 149, while 2.4 GHz coexistence selected 20 MHz after scanning.
Wi-Fi tools/firmware and the signed CN regulatory database remain available,
with manual startup. Ethernet is skipped per user request. Root filesystem and
all prototype settings remain in RAM; NAND write paths remain disabled.
