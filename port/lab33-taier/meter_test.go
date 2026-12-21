package main

import (
	"encoding/json"
	"os"
	"testing"
)

func TestRanking(t *testing.T) {
	l := []candidate{{Server{}, 8, 1}, {Server{}, 45, 2}, {Server{}, 30, 2}}
	rank(l)
	if l[0].ms != 30 || l[2].ms != 8 {
		t.Fatal(l)
	}
	for _, s := range []string{"127.0.0.1", "192.168.77.1", "100.64.1.2", "fe80::1", "::1", "fc00::1", "bad", "0.0.0.0"} {
		if valid(Server{HostIP: s, Port: 80}, false) || valid(Server{HostIP: s, Port: 80}, true) {
			t.Fatal(s)
		}
	}
	if valid(Server{HostIP: "1.1.1.1", Port: 80}, true) || !valid(Server{HostIP: "1.1.1.1", Port: 80}, false) {
		t.Fatal("family")
	}
	p, c, e := resolveLocation("南宁")
	if p != "广西" || c != "南宁" || e != nil {
		t.Fatal(p, c, e)
	}
}
func TestSnapshot(t *testing.T) {
	path, _ := os.Getwd()
	defer os.Chdir(path)
	if e := os.Chdir(t.TempDir()); e != nil {
		t.Fatal(e)
	}
	publishSample(1, 4, 65.3)
	publishSample(5, 4, 85.245)
	b, e := os.ReadFile("result")
	var v struct {
		Warm    bool
		Samples []float64
	}
	if e != nil || json.Unmarshal(b, &v) != nil || v.Warm || len(v.Samples) != 2 || v.Samples[0] != 65.3 {
		t.Fatal(string(b), e)
	}
}
func TestCross(t *testing.T) {
	l := []candidate{{Server{Oper: "移动"}, 8, 2}, {Server{Oper: "广电"}, 60, 2}, {Server{Oper: "电信"}, 30, 2}}
	prefer(l, "广电")
	if l[0].server.Oper != "广电" || l[1].ms != 8 {
		t.Fatal(l)
	}
	r := object{}
	label(r, l[1], "南宁", "广电")
	if r["network"] != "cross" || r["region"] != "南宁移动" {
		t.Fatal(r)
	}
	label(r, l[0], "南宁", provider("中国广电"))
	if r["network"] != "same" {
		t.Fatal(r)
	}
	label(r, l[1], "南宁", provider("?"))
	if r["network"] != "unknown" {
		t.Fatal(r)
	}
}
