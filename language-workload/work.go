// The workload in Go. work FILE WARMUPS RUNS prints the milliseconds of each timed run,
// the result and the peak memory.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"
)

type order struct {
	Customer *string `json:"customer"`
	Quantity *int64  `json:"quantity"`
	Cents    *int64  `json:"cents"`
}

type total struct {
	Customer string `json:"customer"`
	Orders   int64  `json:"orders"`
	Cents    int64  `json:"cents"`
}

type answer struct {
	Orders    int64   `json:"orders"`
	Refused   int64   `json:"refused"`
	Customers int     `json:"customers"`
	Top       []total `json:"top"`
}

func (o order) valid() bool {
	return o.Customer != nil && *o.Customer != "" &&
		o.Quantity != nil && *o.Quantity >= 1 && *o.Quantity <= 1000 &&
		o.Cents != nil && *o.Cents >= 0 && *o.Cents <= 10_000_000
}

func work(path string) (string, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	totals := map[string]*total{}
	a := answer{Top: []total{}}
	for _, line := range bytes.Split(data, []byte("\n")) {
		if len(line) == 0 {
			continue
		}
		var o order
		if json.Unmarshal(line, &o) != nil || !o.valid() {
			a.Refused++
			continue
		}
		a.Orders++
		t := totals[*o.Customer]
		if t == nil {
			t = &total{Customer: *o.Customer}
			totals[*o.Customer] = t
		}
		t.Orders++
		t.Cents += *o.Quantity * *o.Cents
	}
	a.Customers = len(totals)
	for _, t := range totals {
		a.Top = append(a.Top, *t)
	}
	sort.Slice(a.Top, func(i, j int) bool {
		if a.Top[i].Cents != a.Top[j].Cents {
			return a.Top[i].Cents > a.Top[j].Cents
		}
		return a.Top[i].Customer < a.Top[j].Customer
	})
	if len(a.Top) > 10 {
		a.Top = a.Top[:10]
	}
	var out bytes.Buffer
	e := json.NewEncoder(&out)
	e.SetEscapeHTML(false)
	if err := e.Encode(a); err != nil {
		return "", err
	}
	return strings.TrimSpace(out.String()), nil
}

func main() {
	warmups, err1 := strconv.Atoi(os.Args[2])
	runs, err2 := strconv.Atoi(os.Args[3])
	if err1 != nil || err2 != nil {
		fmt.Fprintln(os.Stderr, "work FILE WARMUPS RUNS")
		os.Exit(2)
	}
	result, times := "", []string{}
	for i := 0; i < warmups+runs; i++ {
		start := time.Now()
		r, err := work(os.Args[1])
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		result = r
		if i >= warmups {
			times = append(times, strconv.FormatFloat(float64(time.Since(start).Nanoseconds())/1e6, 'f', 3, 64))
		}
	}
	fmt.Println(strings.Join(times, " "))
	fmt.Println(result)
	status, err := os.ReadFile("/proc/self/status")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	// Peak memory in kB, as the kernel counted it.
	_, after, _ := strings.Cut(string(status), "VmHWM:")
	fmt.Println(strings.Fields(after)[0])
}
