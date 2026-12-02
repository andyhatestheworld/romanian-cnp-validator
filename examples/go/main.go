// Terminal playground for the Go package. Uses the local source in packages/go.
//
//	go -C examples/go run .                                       interactive menu
//	go -C examples/go run . validate 1900101120013
//	go -C examples/go run . generate --sex=female --min-age=18 --max-age=30 --count=5 --seed=42
//	go -C examples/go run . test vectors
//	go -C examples/go run . test mine                              # runs examples/go/my_tests.txt
//	go -C examples/go run . test stress --count=20000
//
// The test commands exit with code 1 when a test fails.
package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"math/rand/v2"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"

	cnp "github.com/andyhatestheworld/romanian-cnp-validator/packages/go"
)

type outcome struct {
	name, input string
	passed      bool
	details     string
}

var (
	root  = findRoot()
	stdin = bufio.NewScanner(os.Stdin)
)

var errEndOfInput = errors.New("end of input")

func main() {
	var positional []string
	opt := map[string]string{}
	for _, a := range os.Args[1:] {
		switch {
		case strings.HasPrefix(a, "--"):
			key, value, found := strings.Cut(a[2:], "=")
			if !found {
				value = "true"
			}
			opt[key] = value
		case a == "-v":
			opt["verbose"] = "true"
		default:
			positional = append(positional, a)
		}
	}
	os.Exit(run(positional, opt))
}

func run(args []string, opt map[string]string) int {
	_, verbose := opt["verbose"]
	var date *time.Time
	if d, ok := opt["date"]; ok {
		t, err := parseDate(d)
		if err != nil {
			fmt.Println("Error:", err)
			return 1
		}
		date = &t
	}
	switch {
	case len(args) == 0:
		return menu()
	case args[0] == "validate":
		for _, c := range args[1:] {
			check(c, date)
		}
		return 0
	case args[0] == "generate":
		opts := []cnp.Option{}
		switch opt["sex"] {
		case "male":
			opts = append(opts, cnp.WithSex(cnp.Male))
		case "female":
			opts = append(opts, cnp.WithSex(cnp.Female))
		}
		if b, ok := opt["birth-date"]; ok {
			t, err := parseDate(b)
			if err != nil {
				fmt.Println("Error:", err)
				return 1
			}
			opts = append(opts, cnp.WithBirthDate(t))
		}
		opts = append(opts, cnp.WithAgeRange(atoi(opt["min-age"], 0), atoi(opt["max-age"], 100)))
		if c, ok := opt["county"]; ok {
			opts = append(opts, cnp.WithCounty(c))
		}
		if _, ok := opt["resident"]; ok {
			opts = append(opts, cnp.WithResident())
		}
		if date != nil {
			opts = append(opts, cnp.WithReferenceDate(*date))
		}
		if s, ok := opt["seed"]; ok {
			seed := uint64(atoi(s, 0))
			opts = append(opts, cnp.WithRand(rand.New(rand.NewPCG(seed, seed))))
		}
		for i := 0; i < atoi(opt["count"], 1); i++ {
			c, err := cnp.Generate(opts...)
			if err != nil {
				fmt.Println("Error:", err)
				return 1
			}
			fmt.Println(c)
		}
		return 0
	case args[0] == "test" && len(args) >= 2:
		switch args[1] {
		case "vectors":
			return testVectors(verbose)
		case "mine":
			path := filepath.Join(root, "examples", "go", "my_tests.txt")
			if len(args) > 2 {
				path = args[2]
			}
			return testMine(path, date, verbose)
		case "stress":
			var seed *uint64
			if s, ok := opt["seed"]; ok {
				v := uint64(atoi(s, 0))
				seed = &v
			}
			return testStress(atoi(opt["count"], 10000), seed)
		}
	}
	return usage()
}

// ---- helpers ------------------------------------------------------------------------

func findRoot() string {
	dir, _ := os.Getwd()
	for d := dir; ; d = filepath.Dir(d) {
		if _, err := os.Stat(filepath.Join(d, "spec", "test-vectors.json")); err == nil {
			return d
		}
		if filepath.Dir(d) == d {
			return dir
		}
	}
}

func atoi(s string, fallback int) int {
	if n, err := strconv.Atoi(s); err == nil {
		return n
	}
	return fallback
}

func parseDate(s string) (time.Time, error) {
	t, err := time.Parse("2006-01-02", s)
	if err != nil {
		return time.Time{}, fmt.Errorf("date must be a real date in YYYY-MM-DD format, got %q", s)
	}
	return t, nil
}

func at(date *time.Time) time.Time {
	if date != nil {
		return *date
	}
	return time.Now()
}

func boolText(b bool) string { return strconv.FormatBool(b) }

func check(c string, date *time.Time) {
	info, err := cnp.ParseAt(c, at(date))
	if err != nil {
		code := cnp.ErrorCode(err)
		fmt.Printf("%s: INVALID (%s) %s\n", c, code, code.Message())
		return
	}
	iso := info.County.ISO3166_2
	if iso == "" {
		iso = "no ISO code"
	}
	fmt.Printf("%s: VALID\n", c)
	for _, row := range [][2]string{
		{"sex", info.Sex.String()},
		{"birth date", info.BirthDate.Format("2006-01-02")},
		{"age", strconv.Itoa(info.Age)},
		{"century inferred", boolText(info.CenturyInferred)},
		{"resident", boolText(info.Resident)},
		{"county", fmt.Sprintf("%s - %s (%s, %s)", info.County.Code, info.County.Name, iso, info.County.Type)},
		{"sequence", fmt.Sprintf("%03d", info.Sequence)},
		{"control digit", strconv.Itoa(info.ControlDigit)},
	} {
		fmt.Printf("  %-17s %s\n", row[0], row[1])
	}
}

func compareFields(info cnp.Info, expected map[string]string) []string {
	actual := map[string]string{
		"sex":             info.Sex.String(),
		"birthDate":       info.BirthDate.Format("2006-01-02"),
		"age":             strconv.Itoa(info.Age),
		"county":          info.County.Code,
		"countyCode":      info.County.Code,
		"resident":        boolText(info.Resident),
		"centuryInferred": boolText(info.CenturyInferred),
		"sequence":        strconv.Itoa(info.Sequence),
	}
	aliases := map[string]string{"birth_date": "birthDate", "century_inferred": "centuryInferred", "county_code": "countyCode"}
	var problems []string
	for key, value := range expected {
		if a, ok := aliases[key]; ok {
			key = a
		}
		got, ok := actual[key]
		switch {
		case !ok:
			problems = append(problems, key+": unknown field")
		case got != value && got != strings.ToLower(value):
			problems = append(problems, fmt.Sprintf("%s: expected %s, got %s", key, value, got))
		}
	}
	return problems
}

func runCase(name, c, expected string, fields map[string]string, reference time.Time) outcome {
	info, err := cnp.ParseAt(c, reference)
	if expected == "valid" {
		if err != nil {
			return outcome{name, c, false, "expected valid, got " + string(cnp.ErrorCode(err))}
		}
		problems := compareFields(info, fields)
		return outcome{name, c, len(problems) == 0, strings.Join(problems, "; ")}
	}
	if err == nil {
		return outcome{name, c, false, "expected " + expected + ", but the CNP is valid"}
	}
	if got := string(cnp.ErrorCode(err)); got != expected {
		return outcome{name, c, false, "expected " + expected + ", got " + got}
	}
	return outcome{name, c, true, ""}
}

func report(outcomes []outcome, verbose bool) int {
	shown, failed := false, 0
	for _, o := range outcomes {
		if !o.passed {
			failed++
		}
		if !verbose && o.passed {
			continue
		}
		shown = true
		status := "PASS"
		if !o.passed {
			status = "FAIL"
		}
		fmt.Printf("%s  %-15s %s\n", status, o.input, o.name)
		if o.details != "" {
			fmt.Printf("      %s\n", o.details)
		}
	}
	if shown {
		fmt.Println()
	}
	if failed > 0 {
		fmt.Printf("FAIL: %d of %d tests failed.\n", failed, len(outcomes))
		return 1
	}
	fmt.Printf("PASS: all %d tests passed.\n", len(outcomes))
	return 0
}

// ---- tests --------------------------------------------------------------------------------

func testVectors(verbose bool) int {
	raw, err := os.ReadFile(filepath.Join(root, "spec", "test-vectors.json"))
	if err != nil {
		fmt.Println("Error:", err)
		return 1
	}
	var v struct {
		ReferenceDate string `json:"referenceDate"`
		Valid         []struct {
			CNP         string                 `json:"cnp"`
			Description string                 `json:"description"`
			Expected    map[string]interface{} `json:"expected"`
		} `json:"valid"`
		Invalid []struct {
			CNP         string `json:"cnp"`
			Description string `json:"description"`
			Error       string `json:"error"`
		} `json:"invalid"`
	}
	if err := json.Unmarshal(raw, &v); err != nil {
		fmt.Println("Error:", err)
		return 1
	}
	reference, _ := parseDate(v.ReferenceDate)
	var outcomes []outcome
	for _, c := range v.Valid {
		fields := map[string]string{}
		for k, val := range c.Expected {
			fields[k] = fmt.Sprint(val)
		}
		outcomes = append(outcomes, runCase(c.Description, c.CNP, "valid", fields, reference))
	}
	for _, c := range v.Invalid {
		o := runCase(c.Description+" ("+c.Error+")", c.CNP, c.Error, nil, reference)
		o.input = "'" + c.CNP + "'"
		outcomes = append(outcomes, o)
	}
	fmt.Printf("Shared test vectors (reference date %s)\n\n", v.ReferenceDate)
	return report(outcomes, verbose)
}

func testMine(path string, date *time.Time, verbose bool) int {
	file, err := os.Open(path)
	if err != nil {
		fmt.Println(path, "not found.")
		return 1
	}
	defer file.Close()
	reference := at(date)
	var outcomes []outcome
	scanner := bufio.NewScanner(file)
	for number := 1; scanner.Scan(); number++ {
		parts := strings.Fields(scanner.Text())
		if len(parts) == 0 || strings.HasPrefix(parts[0], "#") {
			continue
		}
		expected := "valid"
		if len(parts) > 1 {
			expected = parts[1]
		}
		fields := map[string]string{}
		var unreadable []string
		for _, token := range parts[min(2, len(parts)):] {
			if key, value, ok := strings.Cut(token, "="); ok && key != "" {
				fields[key] = value
			} else {
				unreadable = append(unreadable, token)
			}
		}
		label := "valid"
		if len(parts) > 1 {
			label = strings.Join(parts[1:], " ")
		}
		name := fmt.Sprintf("line %d: %s", number, label)
		if len(unreadable) > 0 {
			outcomes = append(outcomes, outcome{name, parts[0], false,
				fmt.Sprintf("cannot read %q, use key=value", strings.Join(unreadable, " "))})
			continue
		}
		outcomes = append(outcomes, runCase(name, parts[0], expected, fields, reference))
	}
	if len(outcomes) == 0 {
		fmt.Println("No tests to run.")
		return 0
	}
	fmt.Printf("Your tests from %s (reference date %s)\n\n", filepath.Base(path), reference.Format("2006-01-02"))
	return report(outcomes, verbose)
}

func testStress(count int, seed *uint64) int {
	rng := rand.New(rand.NewPCG(rand.Uint64(), rand.Uint64()))
	if seed != nil {
		rng = rand.New(rand.NewPCG(*seed, *seed))
	}
	reference := time.Now()
	var codes []string
	for _, c := range cnp.Counties() {
		if c.Code != "47" && c.Code != "48" {
			codes = append(codes, c.Code)
		}
	}
	var failures []outcome
	started := time.Now()
	for i := 0; i < count && len(failures) < 20; i++ {
		sex := cnp.Male
		if rng.IntN(2) == 1 {
			sex = cnp.Female
		}
		resident := rng.IntN(4) == 0
		county := codes[rng.IntN(len(codes))]
		options := fmt.Sprintf("sex=%s resident=%t county=%s age=18-80", sex, resident, county)
		opts := []cnp.Option{cnp.WithSex(sex), cnp.WithCounty(county), cnp.WithAgeRange(18, 80),
			cnp.WithReferenceDate(reference), cnp.WithRand(rng)}
		if resident {
			opts = append(opts, cnp.WithResident())
		}
		c, err := cnp.Generate(opts...)
		if err != nil {
			failures = append(failures, outcome{options, "(none)", false, err.Error()})
			continue
		}
		info, err := cnp.ParseAt(c, reference)
		var problems []string
		if err != nil {
			problems = []string{string(cnp.ErrorCode(err))}
		} else {
			problems = compareFields(info, map[string]string{"sex": sex.String(), "resident": boolText(resident), "county": county})
			if info.Age < 18 || info.Age > 80 {
				problems = append(problems, fmt.Sprintf("age %d outside 18-80", info.Age))
			}
		}
		if len(problems) > 0 {
			failures = append(failures, outcome{options, c, false, strings.Join(problems, "; ")})
		}
	}
	if len(failures) == 0 {
		fmt.Printf("PASS: %d generated CNPs, all valid and matching their options (%d ms).\n", count, time.Since(started).Milliseconds())
		return 0
	}
	report(failures, false)
	return 1
}

// ---- interactive menu ----------------------------------------------------------------------

func ask(prompt, fallback string) string {
	if fallback != "" {
		fmt.Printf("%s [%s]: ", prompt, fallback)
	} else {
		fmt.Printf("%s: ", prompt)
	}
	if !stdin.Scan() {
		panic(errEndOfInput)
	}
	if line := strings.TrimSpace(stdin.Text()); line != "" {
		return line
	}
	return fallback
}

func menu() (code int) {
	defer func() {
		if r := recover(); r != nil {
			if r != errEndOfInput {
				panic(r)
			}
			fmt.Println()
			code = 130
		}
	}()
	actions := []struct {
		label string
		run   func()
	}{
		{"Validate & parse a CNP", func() { check(ask("CNP", ""), nil) }},
		{"Generate CNPs", func() {
			opts := []cnp.Option{}
			switch ask("Sex (male/female, empty = any)", "") {
			case "male":
				opts = append(opts, cnp.WithSex(cnp.Male))
			case "female":
				opts = append(opts, cnp.WithSex(cnp.Female))
			}
			opts = append(opts, cnp.WithAgeRange(atoi(ask("Minimum age", "0"), 0), atoi(ask("Maximum age", "100"), 100)))
			if county := ask("County code (empty = any)", ""); county != "" {
				opts = append(opts, cnp.WithCounty(county))
			}
			if strings.HasPrefix(ask("Foreign resident? (y/n)", "n"), "y") {
				opts = append(opts, cnp.WithResident())
			}
			count := atoi(ask("How many", "5"), 5)
			for i := 0; i < count; i++ {
				c, err := cnp.Generate(opts...)
				if err != nil {
					fmt.Println("Error:", err)
					return
				}
				fmt.Println(c)
			}
		}},
		{"Run the shared test vectors", func() { testVectors(true) }},
		{"Run your own tests (my_tests.txt)", func() { testMine(filepath.Join(root, "examples", "go", "my_tests.txt"), nil, true) }},
		{"Run the generator stress test", func() { testStress(atoi(ask("How many", "10000"), 10000), nil) }},
	}
	fmt.Println("Romanian CNP Validator: Go playground")
	for {
		fmt.Println()
		for i, a := range actions {
			fmt.Printf("  %d. %s\n", i+1, a.label)
		}
		fmt.Print("  q. Quit\n\n")
		choice := strings.ToLower(ask("Choose", ""))
		if choice == "q" || choice == "quit" || choice == "exit" {
			return 0
		}
		n, err := strconv.Atoi(choice)
		if err != nil || n < 1 || n > len(actions) {
			fmt.Println("Unknown choice.")
			continue
		}
		fmt.Println()
		actions[n-1].run()
	}
}

func usage() int {
	fmt.Print(`Usage (prefix with: go -C examples/go run .):
  (no command)                                    interactive menu
  validate CNP [CNP ...] [--date=YYYY-MM-DD]
  generate [--sex=male|female] [--birth-date=YYYY-MM-DD]
           [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]
  test vectors [-v]
  test mine [FILE] [--date=YYYY-MM-DD] [-v]
  test stress [--count=N] [--seed=N]
`)
	return 2
}
