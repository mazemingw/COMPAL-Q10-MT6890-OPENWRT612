# Q10 MODEM3 — Wi-Fi and 5G data validated

Current hardware result: PMIC bindings applied/read back; MD Ready; SIM ready;
China Broadnet 46015 registered using NR access type 11; cbnet data call result
0 on ccmni2. DNS, HTTP and a later 20/20 ping test passed. User confirmed both
Wi-Fi bands browse with mobile data off. All 136 protected RAM-file hashes
remain unchanged. Full session record: `evidence/openwrt-modem3/SUCCESSFUL-RUNTIME.md`.
Automatic boot and persistent rootfs/overlay remain unfinished.

The preparation notes below are preserved as the pre-test scope.

MODEM2 hardware evidence: MD1 off/on completed, modem Ready (state 4), SIM
`MIPC_SIM_STATUS_COMPLETE_READY`. Radio-on then caused
`mcu/driver/serdes_drv/l1p5/src/drv_serdes_l1p5.c:469` assert and state 5.
The AP exception dump hit an alignment Oops in `ccci_util_mem_dump`, so a
separate fixed-address read-only shared-RAM snapshot extracted the assert.
All 136 protected RAM file hashes still matched after the exception.

A PMIC-read-only helper confirmed chip ID `3030` at SWCID0/1 `0x000a/0x000b`.
Eight RF/modem LP fields differed from the Q10 original kernel's setup.
The field addresses and masks were cross-checked against the cached public SDK
LP source, its compiled function offsets, and Q10's original boot log. The
source proof is `evidence/openwrt-modem3/pmic-lp-source-proof.json`.

MODEM3 retains the working MD1 sequence and adds:

- Mainline PMIF controller as a manual module, Q10 primary PMIF register windows
  and clock IDs, AP software channel 2, PMIC USID 4.
- Manual PMIC driver: checks exact ID 3030, exposes read-only status, applies
  only 24 fixed masked control fields when explicitly requested. Preflight
  reads all fields; write/readback failure attempts masked rollback. It touches
  no voltage selector, charger or battery register. Ambiguous SRCLKEN14 fields
  remain untouched.
- IO-accessor copies for both debug dump functions, including short MMIO tails;
  ordinary vectorized memcpy no longer reads their Device-mapped source.

The user confirmed China Broadnet MCC/MNC 46015, APN `cbnet`.
The subsequent hardware trial demonstrated registration and cellular Internet;
long-duration RF stability and throughput remain untested.

## Signed package

`C:\q10-openwrt-modem3-20261212\flash-diagnostic-boot-a.xml`

SP Flash Tool: **Download Only, boot_a only**, user performs the flash and
records TTL (921600/8N1/no flow). Keep the original battery connected.

Candidate: `boot-q10-openwrt-modem3-signed.img`, 33,554,432 bytes.
SHA-256: `ea056cd8107c00ff19d183822a4a11ab9ef23b5e1047be7a747a44da4785265f`.
Kernel: `6.12.118-q10-openwrt-modem3`.
Image SHA-256: `92da8a2d66366cc30aa592a5f0188c4e26ad842fd9969abb46b818f06791d8ad`.

After boot run separately: `uname -r`, `passwd` (agreed password), `q10-usb-up`,
`q10-modem-probe`. SSH management is `192.168.77.1`. The PMIC helper remains
manual; `q10-modem-pmic-probe` loads its two modules and reads status only.
An explicit write of `1` to the matching `q10_rf/apply` attribute applies the
reviewed bindings before starting the isolated vendor modem programs.

## Completed checks and remaining limits

Two QEMU boots passed, including the Q10 load alignment and loading all eleven
custom modules. There are 2,502 artifact checks and 23 independent signature/
partition checks. The actual IO copy passed 1,048 length/alignment cases with
ASan/UBSan, including the faulting 12-byte tail. The PMIC engine passed all 256
initial byte values and injected preflight/write/readback failures, preserving
unrelated bits and rolling back transient failures. QEMU does not test actual
PMIC transactions or RF hardware. Reports and compiled sources are preserved
in `out/openwrt-modem3/`.

Everything still runs in RAM. NAND modules retain their permanent write guards;
the private vendor chroot sees regular RAM files at its block-style paths and
an explicit modem character-device allowlist. Boot_b, rootfs and device-specific
flash data are not selected for writing. Automatic A/B fallback is unverified.
Ethernet remains skipped; persistent OpenWrt storage, thermal/battery support
and full target/package integration remain separate unfinished work.
