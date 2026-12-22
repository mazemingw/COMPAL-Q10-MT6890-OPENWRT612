package main

import (
	"encoding/json"
	"fmt"
	"math"
	"net/http"
	"net/netip"
	"os"
	"sort"
	"strings"
	"sync"
	"time"
)

type object = map[string]any
type candidate struct {
	server Server
	ms     float64
	good   int
}

func noRedirect(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
func valid(s Server, six bool) bool {
	ip, err := netip.ParseAddr(s.HostIP)
	if err != nil || ip.Zone() != "" || ip.Is4In6() || ip.Is6() != six || !ip.IsGlobalUnicast() || ip.IsPrivate() || s.Port < 1 || s.Port > 65535 {
		return false
	}
	if six {
		return ip.As16()[0]>>5 == 1
	}
	a := ip.As4()
	return a[0] > 0 && a[0] < 224 && !(a[0] == 100 && a[1] >= 64 && a[1] < 128)
}
func sample(s Server) candidate {
	var total float64
	good := 0
	for i := 0; i < 2; i++ {
		t := time.Now()
		c, err := dialTCP(hostPort(s.HostIP, s.Port), 1200*time.Millisecond)
		if err == nil {
			total += time.Since(t).Seconds() * 1000
			good++
			c.Close()
		}
	}
	if good > 0 {
		total /= float64(good)
	}
	return candidate{s, total, good}
}
func rank(list []candidate) {
	sort.SliceStable(list, func(i, j int) bool {
		if list[i].good != list[j].good {
			return list[i].good > list[j].good
		}
		return list[i].ms < list[j].ms
	})
}
func find(base string, info ClientInfo, prov, city, carrier string, six bool) []candidate {
	var wg sync.WaitGroup
	operators := []string{"电信", "联通", "移动", "广电"}
	sets := make([][]Server, len(operators))
	for i, isp := range operators {
		if carrier != "auto" && carrier != isp {
			continue
		}
		wg.Add(1)
		go func(i int, isp string) {
			defer wg.Done()
			items, _ := matchServers(base, info.IP, prov, city, isp, six)
			for _, s := range filterServers(items, city, isp) {
				if valid(s, six) {
					sets[i] = append(sets[i], s)
					if len(sets[i]) >= 2 {
						break
					}
				}
			}
		}(i, isp)
	}
	wg.Wait()
	seen := map[string]bool{}
	ch := make(chan candidate, 8)
	for _, items := range sets {
		for _, s := range items {
			k := hostPort(s.HostIP, s.Port)
			if seen[k] {
				continue
			}
			seen[k] = true
			go func(s Server) { ch <- sample(s) }(s)
		}
	}
	var list []candidate
	for range seen {
		a := <-ch
		if a.good > 0 {
			list = append(list, a)
		}
	}
	rank(list)
	return list
}
func provider(s string) string {
	for _, v := range []string{"广电", "移动", "电信", "联通"} {
		if strings.Contains(s, v) {
			return v
		}
	}
	return ""
}
func prefer(l []candidate, op string) {
	rank(l)
	if op != "" {
		sort.SliceStable(l, func(i, j int) bool { return l[i].server.Oper == op && l[j].server.Oper != op })
	}
}
func choose(base string, info ClientInfo, city, carrier string, six bool) (string, []candidate) {
	if city != "auto" {
		p, c, _ := resolveLocation(city)
		return c, find(base, info, p, c, carrier, six)
	}
	prov := normalizeProvince(info.Province)
	capCity := provinceCity[prov]
	var local []candidate
	if capCity != "" {
		local = find(base, info, prov, capCity, "auto", six)
		prefer(local, carrier)
		if len(local) > 0 && (carrier == "" || local[0].server.Oper == carrier) {
			return capCity, local
		}
		for i := range local {
			local[i].server.City = capCity
		}
	}
	// Try same-provider hubs before crossing networks. Only use the other
	// providers in the hubs when there was no reachable local candidate.
	query := carrier
	if len(local) == 0 || query == "" {
		query = "auto"
	}
	ch := make(chan []candidate, len(bsg))
	n := 0
	for _, loc := range bsg {
		if loc[1] == capCity {
			continue
		}
		n++
		go func(p, c string) {
			v := find(base, info, p, c, query, six)
			for i := range v {
				v[i].server.City = c
			}
			ch <- v
		}(loc[0], loc[1])
	}
	for i := 0; i < n; i++ {
		local = append(local, (<-ch)...)
	}
	prefer(local, carrier)
	return "", local
}
func label(row object, a candidate, city, op string) {
	if city == "" {
		city = normalizeProvince(a.server.City)
	}
	row["region"] = city + a.server.Oper
	row["rtt"] = fmtMS(a.ms)
	row["network"] = "unknown"
	if op != "" {
		if a.server.Oper == op {
			row["network"] = "same"
		} else {
			row["network"] = "cross"
		}
	}
}

var out = object{"state": "running"}
var series []float64

func save() {
	b, e := json.Marshal(out)
	if e != nil {
		panic(e)
	}
	if err := os.WriteFile("pending", b, 0600); err != nil {
		panic(err)
	}
	if err := os.Rename("pending", "result"); err != nil {
		panic(err)
	}
}
func publishSample(index, preheat int, speed float64) {
	series = append(series, math.Round(speed*100)/100)
	out["samples"] = series
	out["warm"] = index <= preheat
	save()
}
func measure(a candidate, uuid, mode, city string, row object) bool {
	s := a.server
	defer dequeue(s, uuid)
	if city == "" {
		city = normalizeProvince(s.City)
	}
	row["region"] = city + s.Oper
	row["rtt"] = fmtMS(a.ms)
	good := true
	for _, m := range []string{"single", "multi"} {
		if mode != "both" && mode != m {
			continue
		}
		for _, dir := range []string{"down", "up"} {
			threads := 1
			if m == "multi" {
				threads = 8
				if dir == "up" {
					threads = 4
				}
			}
			out["phase"] = dir
			out["mode"] = m
			out["warm"] = true
			series = nil
			out["samples"] = []float64{}
			save()
			value := runPhase(s, uuid, dir == "down", threads, 5, 500)
			row[m+"_"+dir] = fmtSpeed(value)
			row[m+"_"+dir+"_samples"] = series
			save()
			if value < 0.001 {
				good = false
			}
		}
	}
	return good
}
func main() {
	if len(os.Args) != 5 {
		return
	}
	city, isp, mode, family := os.Args[1], os.Args[2], os.Args[3], os.Args[4]
	if mode != "single" && mode != "multi" && mode != "both" && mode != "probe" {
		return
	}
	out["phase"] = "locate"
	out["auto"] = city == "auto"
	save()
	base, info, err := fetchClient()
	if err != nil {
		out["state"] = "failed"
		out["reason"] = "locate"
		save()
		return
	}
	userIP := ""
	if ip, err := netip.ParseAddr(strings.TrimSpace(info.IP)); err == nil && ip.Zone() == "" && ip.IsGlobalUnicast() {
		userIP = ip.Unmap().String()
	}
	exit := provider(info.Oper)
	registered := provider(os.Getenv("Q10_NETWORK"))
	preferred := registered
	if preferred == "" {
		preferred = exit
	}
	if city == "auto" && isp != "auto" {
		preferred = isp
	}
	if city == "auto" {
		isp = preferred
	}
	var rows []object
	anyOK := false
	for _, f := range []string{"v4", "v6"} {
		if family != "both" && family != f {
			continue
		}
		row := object{"family": "IP" + f, "exit": exit, "registered": registered, "preferred": preferred}
		rows = append(rows, row)
		out = object{"user_ip": userIP, "state": "running", "family": "IP" + f, "phase": "select", "auto": city == "auto", "rows": rows}
		save()
		name, list := choose(base, info, city, isp, f == "v6")
		row["available"] = len(list)
		if len(list) == 0 {
			row["reason"] = "node"
			save()
			continue
		}
		if mode == "probe" {
			a := list[0]
			label(row, a, name, preferred)
			if name == "" {
				name = normalizeProvince(a.server.City)
			}
			row["region"] = name + a.server.Oper
			row["rtt"] = fmtMS(a.ms)
			anyOK = true
			continue
		}
		row["reason"] = "queue"
		id := makeIMEI()
		for i, a := range list {
			if i == 3 {
				break
			}
			label(row, a, name, preferred)
			out["phase"] = "queue"
			save()
			uuid, err := enqueue(a.server, id, 200)
			if err != nil || uuid == "" || len(uuid) > 256 || strings.ContainsAny(uuid, "\r\n \t") {
				continue
			}
			delete(row, "reason")
			if !measure(a, uuid, mode, name, row) {
				row["reason"] = "partial"
			}
			for _, key := range []string{"single_down", "single_up", "multi_down", "multi_up"} {
				if v, ok := row[key].(string); ok && v != "failed" {
					anyOK = true
				}
			}
			break
		}
	}
	state := "failed"
	if anyOK {
		state = "done"
	}
	out = object{"user_ip": userIP, "state": state, "rows": rows, "auto": city == "auto", "time": time.Now().Unix()}
	save()
	if mode == "probe" {
		fmt.Println(state)
	}
}
