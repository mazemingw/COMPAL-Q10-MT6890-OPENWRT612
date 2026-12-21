// SPDX-License-Identifier: GPL-2.0-only
/*
 * Q10 IMEI write-permission patch helper.
 *
 * Erases one NAND erase block, writes a block image (256 KiB) into it,
 * verifies the read-back, and reports failure via exit status.
 * Needed because the Q10 OpenWrt rootfs has no mtd-utils
 * (flash_erase/nandwrite); the kernel driver itself exposes
 * mtd->_erase (nand_erase) and mtd->_write (nand_write).
 *
 * usage: q10-imei-blk <mtddev> <byte-offset> <file>
 *
 * The file length must be exactly one erase block (erasesize).
 * Returns 0 on success (erased + written + verified), non-zero otherwise.
 */
#include <errno.h>
#include <fcntl.h>
#include <mtd/mtd-user.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int write_all(int fd, const void *buf, size_t len)
{
	const char *p = buf;
	while (len) {
		ssize_t n = write(fd, p, len);
		if (n < 0) {
			if (errno == EINTR) continue;
			return -1;
		}
		if (n == 0) return -1;
		p += n;
		len -= (size_t)n;
	}
	return 0;
}

static int read_all(int fd, void *buf, size_t len)
{
	char *p = buf;
	while (len) {
		ssize_t n = read(fd, p, len);
		if (n < 0) {
			if (errno == EINTR) continue;
			return -1;
		}
		if (n == 0) return -1;
		p += n;
		len -= (size_t)n;
	}
	return 0;
}

int main(int argc, char **argv)
{
	const char *dev, *file;
	unsigned long off;
	unsigned char *buf = NULL, *back = NULL;
	struct mtd_info_user mi;
	struct erase_info_user ei;
	int fd = -1, f = -1, ret = 1;
	off_t sz;
	size_t i;

	if (argc != 4) {
		fprintf(stderr, "usage: %s <mtddev> <byte-offset> <file>\n", argv[0]);
		return 2;
	}
	dev = argv[1];
	off = strtoul(argv[2], NULL, 0);
	file = argv[3];

	fd = open(dev, O_RDWR | O_SYNC);
	if (fd < 0) {
		perror("open mtd device");
		return 1;
	}

	if (ioctl(fd, MEMGETINFO, &mi) < 0) {
		perror("MEMGETINFO");
		goto out;
	}
	if (!mi.erasesize) {
		fprintf(stderr, "invalid erasesize\n");
		goto out;
	}
	if (off % mi.erasesize) {
		fprintf(stderr, "offset 0x%lx not aligned to erasesize 0x%x\n",
			off, mi.erasesize);
		goto out;
	}
	if (off + mi.erasesize > mi.size) {
		fprintf(stderr, "range past end of device\n");
		goto out;
	}

	f = open(file, O_RDONLY);
	if (f < 0) {
		perror("open image file");
		goto out;
	}
	sz = lseek(f, 0, SEEK_END);
	if (sz < 0) {
		perror("lseek");
		goto out;
	}
	if ((size_t)sz != mi.erasesize) {
		fprintf(stderr, "file size %lld != erasesize %u\n",
			(long long)sz, mi.erasesize);
		goto out;
	}
	if (lseek(f, 0, SEEK_SET) < 0) goto out;

	buf = malloc((size_t)sz);
	back = malloc((size_t)sz);
	if (!buf || !back) {
		fprintf(stderr, "out of memory\n");
		goto out;
	}
	if (read_all(f, buf, (size_t)sz) < 0) {
		perror("read image file");
		goto out;
	}

	/* erase exactly this one block */
	ei.start = (uint32_t)off;
	ei.length = mi.erasesize;
	if (ioctl(fd, MEMERASE, &ei) < 0) {
		perror("MEMERASE");
		goto out;
	}

	/* write data-only image at the same offset */
	if (lseek(fd, (off_t)off, SEEK_SET) < 0) {
		perror("lseek mtd");
		goto out;
	}
	if (write_all(fd, buf, (size_t)sz) < 0) {
		perror("write mtd");
		goto out;
	}
	if (fsync(fd) < 0) {
		perror("fsync");
		goto out;
	}

	/* verify read-back */
	if (lseek(fd, (off_t)off, SEEK_SET) < 0) goto out;
	if (read_all(fd, back, (size_t)sz) < 0) {
		perror("read-back mtd");
		goto out;
	}
	for (i = 0; i < (size_t)sz; i++) {
		if (back[i] != buf[i]) {
			fprintf(stderr, "verify mismatch at 0x%zx: got 0x%02x want 0x%02x\n",
				i, back[i], buf[i]);
			goto out;
		}
	}

	ret = 0;
out:
	if (ret) perror("q10-imei-blk");
	if (f >= 0) close(f);
	if (fd >= 0) close(fd);
	free(buf);
	free(back);
	return ret;
}
