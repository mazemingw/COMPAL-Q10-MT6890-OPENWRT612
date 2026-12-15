obj-m += q10_nandx_repartition1.o
obj-m += q10_pmt_repartition1.o
q10_nandx_repartition1-y := q10_store_policy.o core/nand_device.o core/nand_base.o core/nand_chip.o core/core_io.o core/nand/device_spi.o core/nand/nand_spi.o core/nand/device_slc.o core/nand/nand_slc.o core/nfi/nfi_base.o core/nfi/nfiecc.o core/nfi/nfi_spi.o driver/platform/mt6880/nandx_platform.o driver/bbt/bbt.o driver/kernel/driver.o
ccflags-y += -I$(src)/include/internal -I$(src)/include/kernel -I$(src)/include/platform/mt6880
