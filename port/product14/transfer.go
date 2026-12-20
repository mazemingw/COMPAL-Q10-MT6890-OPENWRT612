// File staging for authenticated LuCI users. Never extract IPK files as root.
// Repackage the compatible OpenWrt tar.gz subset for the native APK database.
package main

import (
	"archive/tar"
	"bytes"
	"compress/gzip"
	"crypto/sha1"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path"
	"regexp"
	"sort"
	"strings"
	"syscall"
)

const dir = "/tmp/q10-transfer"
const max = 64 << 20

func check(e error) {
	if e != nil {
		panic(e)
	}
}
func need(ok bool, msg string) {
	if !ok {
		panic(msg)
	}
}
func hash(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

var nameOK = regexp.MustCompile("^[a-zA-Z0-9][a-zA-Z0-9+_.-]{0,126}$")
var depOK = regexp.MustCompile("^[a-zA-Z0-9][a-zA-Z0-9+_.-]*(?:[=<>~]+[a-zA-Z0-9._+-]+)?$")

func unpack(b []byte, limit int64) map[string][]byte {
	z, e := gzip.NewReader(bytes.NewReader(b))
	check(e)
	defer z.Close()
	tr := tar.NewReader(io.LimitReader(z, limit+2<<20))
	files := map[string][]byte{}
	for {
		h, e := tr.Next()
		if e == io.EOF {
			break
		}
		check(e)
		if h.Typeflag == tar.TypeDir {
			continue
		}
		n := strings.TrimPrefix(h.Name, "./")
		need(h.Typeflag == tar.TypeReg && nameOK.MatchString(n) && len(files) < 32 && h.Size <= limit && files[n] == nil, "不兼容的 IPK 归档")
		files[n], e = io.ReadAll(tr)
		check(e)
		limit -= h.Size
	}
	return files
}
func add(t *tar.Writer, n string, b []byte, mode int64, data bool) {
	h := &tar.Header{Name: n, Size: int64(len(b)), Mode: mode, Typeflag: tar.TypeReg, Format: tar.FormatPAX}
	if data {
		h.PAXRecords = map[string]string{"APK-TOOLS.checksum.SHA1": fmt.Sprintf("%x", sha1.Sum(b))}
	}
	check(t.WriteHeader(h))
	_, e := t.Write(b)
	check(e)
}
func convert(src []byte) []byte {
	outer := unpack(src, max)
	need(strings.TrimSpace(string(outer["debian-binary"])) == "2.0", "需要 OpenWrt tar.gz 格式的 IPK")
	ctl := unpack(outer["control.tar.gz"], 1<<20)
	fields := map[string]string{}
	for _, l := range strings.Split(string(ctl["control"]), "\n") {
		k, v, ok := strings.Cut(l, ":")
		if ok {
			fields[k] = strings.TrimSpace(v)
		}
	}
	n := fields["Package"]
	v := fields["Version"]
	arch := fields["Architecture"]
	need(arch == "all" || arch == "noarch" || arch == "aarch64_generic", "仅支持 all、noarch 或 aarch64_generic")
	need(nameOK.MatchString(n) && !strings.HasPrefix(n, "kmod-") && n != "kernel" && n != "base-files" && n != "libc", "不允许转换内核或基础系统包")
	need(fields["Conflicts"] == "" && fields["Replaces"] == "" && fields["Alternatives"] == "" && fields["Require-User"] == "" && fields["Provides"] == "", "IPK 需要额外的旧版包管理功能，请使用原生 APK")
	v = regexp.MustCompile("-([0-9]+)$").ReplaceAllString(v, "-r$1")
	need(regexp.MustCompile("^[0-9][A-Za-z0-9._+-]*$").MatchString(v), "版本号不兼容，请使用原生 APK")
	info := fmt.Sprintf("pkgname = %s\npkgver = %s\narch = aarch64_generic\npkgdesc = OpenWrt IPK %s\nlicense = %s\n", n, v, n, strings.ReplaceAll(fields["License"], "\r", ""))
	for _, d := range strings.Split(fields["Depends"], ",") {
		d = strings.NewReplacer(" ", "", "(", "", ")", "").Replace(d)
		if d == "" {
			continue
		}
		need(depOK.MatchString(d) && !strings.HasPrefix(d, "kmod-") && !strings.HasPrefix(d, "kernel"), "不兼容的依赖 "+d)
		info += "depend = " + d + "\n"
	}
	gz, e := gzip.NewReader(bytes.NewReader(outer["data.tar.gz"]))
	check(e)
	defer gz.Close()
	tr := tar.NewReader(io.LimitReader(gz, 66<<20))
	var body, head bytes.Buffer
	zip := gzip.NewWriter(&body)
	tw := tar.NewWriter(zip)
	seen := map[string]bool{}
	var list []string
	var total int64
	for {
		h, e := tr.Next()
		if e == io.EOF {
			break
		}
		check(e)
		file := strings.TrimSuffix(strings.TrimPrefix(h.Name, "./"), "/")
		if file == "" || file == "." {
			continue
		}
		need(len(file) < 512 && path.Clean(file) == file && file != ".." && !strings.HasPrefix(file, "../") && !path.IsAbs(file) && !strings.ContainsAny(file, "\r\n") && !seen[file] && len(seen) < 10000, "IPK 路径不兼容")
		seen[file] = true
		top, _, _ := strings.Cut(file, "/")
		need(top == "usr" || top == "www" || top == "etc" || top == "lib" || top == "bin" || top == "sbin" || top == "opt", "不支持的安装目录")
		need(!strings.HasPrefix(file, "lib/modules/") && !strings.HasPrefix(file, "lib/apk/") && !strings.HasPrefix(file, "etc/apk/"), "不允许覆盖内核或包数据库")
		if h.Typeflag == tar.TypeDir {
			check(tw.WriteHeader(&tar.Header{Name: file + "/", Mode: 0755, Typeflag: tar.TypeDir}))
			continue
		}
		need(h.Typeflag == tar.TypeReg && h.Mode&06000 == 0, "IPK 含链接、特殊文件或特殊权限，请使用原生 APK")
		total += h.Size
		need(total <= max, "解压后超过 64 MiB")
		b, e := io.ReadAll(tr)
		check(e)
		add(tw, file, b, h.Mode&0777, true)
		list = append(list, "/"+file)
	}
	need(len(list) > 0, "空软件包")
	for _, d := range []string{"lib", "lib/apk", "lib/apk/packages"} {
		if !seen[d] {
			check(tw.WriteHeader(&tar.Header{Name: d + "/", Mode: 0755, Typeflag: tar.TypeDir}))
		}
	}
	add(tw, "lib/apk/packages/"+n+".list", []byte(strings.Join(list, "\n")+"\n"), 0644, true)
	check(tw.Close())
	check(zip.Close())
	info += fmt.Sprintf("size = %d\ndatahash = %s\n", total+4096, hash(body.Bytes()))
	zip = gzip.NewWriter(&head)
	tw = tar.NewWriter(zip)
	add(tw, ".PKGINFO", []byte(info), 0644, false)
	for _, pair := range [][2]string{{"preinst", ".pre-install"}, {"postinst", ".post-install"}, {"prerm", ".pre-deinstall"}, {"postrm", ".post-deinstall"}} {
		if b := ctl[pair[0]]; len(b) > 0 {
			need(bytes.HasPrefix(b, []byte("#!/bin/sh\n")), "仅支持 sh 安装脚本")
			add(tw, pair[1], append([]byte("#!/bin/sh\nexport pkgname="+n+"\n"), b...), 0755, false)
		}
	}
	check(tw.Flush())
	check(zip.Close())
	return append(head.Bytes(), body.Bytes()...)
}
func main() {
	defer func() {
		if err := recover(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}()
	syscall.Umask(0077)
	if e := os.Mkdir(dir, 0700); e != nil && !os.IsExist(e) {
		check(e)
	}
	st, e := os.Lstat(dir)
	check(e)
	need(st.IsDir() && st.Mode().Perm() == 0700 && st.Sys().(*syscall.Stat_t).Uid == 0, "临时目录权限异常")
	check(os.Chdir(dir))
	args := os.Args[1:]
	need(len(args) > 0, "缺少操作")
	if args[0] == "list" {
		files, e := os.ReadDir(".")
		check(e)
		var stat syscall.Statfs_t
		check(syscall.Statfs(".", &stat))
		items := []map[string]any{}
		for _, f := range files {
			if !f.Type().IsRegular() || strings.HasPrefix(f.Name(), ".") {
				continue
			}
			s, e := f.Info()
			check(e)
			items = append(items, map[string]any{"name": f.Name(), "size": s.Size(), "mtime": s.ModTime().Unix()})
		}
		sort.Slice(items, func(i, j int) bool { return items[i]["mtime"].(int64) > items[j]["mtime"].(int64) })
		check(json.NewEncoder(os.Stdout).Encode(map[string]any{"items": items, "free": stat.Bavail * uint64(stat.Bsize)}))
		return
	}
	need(len(args) >= 2, "未选择文件")
	name := args[1]
	need(regexp.MustCompile("^[a-zA-Z0-9_一-龥][a-zA-Z0-9_.+一-龥-]{0,119}$").MatchString(name), "文件名不支持")
	st, e = os.Lstat(name)
	check(e)
	need(st.Mode().IsRegular(), "请选择普通文件")
	if args[0] == "remove" {
		check(os.Remove(name))
		return
	}
	need(st.Size() <= max && st.Size() > 0, "安装包大小需在 1 字节到 64 MiB 之间")
	ext := strings.ToLower(path.Ext(name))
	need(ext == ".apk" || ext == ".ipk", "仅支持 OpenWrt 软件包")
	data, e := os.ReadFile(name)
	check(e)
	digest := hash(data)
	if args[0] == "digest" {
		fmt.Println(digest)
		return
	}
	need(len(args) == 3 && args[2] == digest && (args[0] == "install" || args[0] == "local"), "上传文件已改变，请重新确认")
	if ext == ".ipk" {
		need(args[0] == "local", "IPK 需单独确认来源")
		data = convert(data)
	}
	tmp, e := os.CreateTemp(dir, ".verified-*.apk")
	check(e)
	defer os.Remove(tmp.Name())
	_, e = tmp.Write(data)
	check(e)
	check(tmp.Close())
	a := []string{"--no-network", "--repositories-file", "/dev/null"}
	if args[0] == "local" {
		a = append(a, "--allow-untrusted")
	}
	a = append(a, "add", tmp.Name())
	cmd := exec.Command("/usr/bin/apk", a...)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	check(cmd.Run())
}
