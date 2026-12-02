// Cross-check runner for the Go package. See ../run.sh.
//
//	run_go validate CORPUS_FILE YYYY-MM-DD
//	run_go generate COUNT YYYY-MM-DD
package main

import (
	"bufio"
	"fmt"
	"math/rand/v2"
	"os"
	"strconv"
	"strings"
	"time"

	cnp "github.com/andyhatestheworld/romanian-cnp-validator/packages/go"
)

func main() {
	mode, arg := os.Args[1], os.Args[2]
	reference, err := time.Parse("2006-01-02", os.Args[3])
	if err != nil {
		panic(err)
	}
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()

	if mode == "validate" {
		raw, err := os.ReadFile(arg)
		if err != nil {
			panic(err)
		}
		lines := strings.Split(string(raw), "\n")
		for _, c := range lines[:len(lines)-1] {
			info, err := cnp.ParseAt(c, reference)
			if err != nil {
				fmt.Fprintf(out, "%s|%s\n", c, cnp.ErrorCode(err))
				continue
			}
			b := func(v bool) int {
				if v {
					return 1
				}
				return 0
			}
			fmt.Fprintf(out, "%s|OK|%s|%s|%d|%d|%d|%s|%d|%d\n", c, info.Sex, info.BirthDate.Format("2006-01-02"),
				info.Age, b(info.CenturyInferred), b(info.Resident), info.County.Code, info.Sequence, info.ControlDigit)
		}
		return
	}

	rng := rand.New(rand.NewPCG(7, 7))
	var codes []string
	for _, c := range cnp.Counties() {
		codes = append(codes, c.Code)
	}
	count, _ := strconv.Atoi(arg)
	for k := 0; k < count; k++ {
		sex := cnp.Male
		if k%2 == 1 {
			sex = cnp.Female
		}
		opts := []cnp.Option{cnp.WithSex(sex), cnp.WithAgeRange(k%40, k%40+5+k%90), cnp.WithReferenceDate(reference), cnp.WithRand(rng)}
		if k%5 == 0 {
			opts = append(opts, cnp.WithCounty(codes[k%len(codes)]))
		}
		if k%3 == 0 {
			opts = append(opts, cnp.WithResident())
		}
		if c, err := cnp.Generate(opts...); err == nil {
			fmt.Fprintln(out, c)
		} // else: a combination that cannot exist (e.g. sector 47 for a 20-year-old)
	}
}
