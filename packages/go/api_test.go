// Mirrors packages/python/tests/test_api.py, packages/javascript/test/api.test.ts,
// packages/php/tests/ApiTest.php, packages/c/tests/test_cpp.cpp,
// packages/csharp/tests/RomanianCnpValidator.Tests/ApiTest.cs and
// packages/java/src/test/java/io/github/andyhatestheworld/cnp/ApiTest.java one-to-one:
// keep the files in sync. Every table entry below is one test, like in the other languages.
package cnp

import (
	"errors"
	"math/rand/v2"
	"strings"
	"testing"
	"time"
)

var ref = date(2026, 12, 1)

func seeded(seed uint64) *rand.Rand { return rand.New(rand.NewPCG(seed, seed)) }

func mustParse(t *testing.T, cnp string, at time.Time) Info {
	t.Helper()
	info, err := ParseAt(cnp, at)
	if err != nil {
		t.Fatalf("%s: %v", cnp, err)
	}
	return info
}

func mustGenerate(t *testing.T, opts ...Option) string {
	t.Helper()
	c, err := Generate(opts...)
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func expectError(t *testing.T, contains string, opts ...Option) {
	t.Helper()
	_, err := Generate(opts...)
	if err == nil || !strings.Contains(err.Error(), contains) {
		t.Fatalf("expected an error containing %q, got %v", contains, err)
	}
}

// ---- ComputeControlDigit -------------------------------------------------------------

func TestControlDigitAppliesTheWeights(t *testing.T) {
	// 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
	if c, err := ComputeControlDigit("190010112001"); ControlKey != "279146358279" || c != 3 || err != nil {
		t.Fatal(c, err)
	}
}

func TestControlDigitRemainder10Becomes1(t *testing.T) {
	if c, _ := ComputeControlDigit("190010112003"); c != 1 {
		t.Fatal(c)
	}
}

func TestControlDigitRejectsAnythingBut12Digits(t *testing.T) {
	for name, bad := range map[string]string{
		"11 digits": "19001011200", "13 digits": "1900101120011", "a letter": "19001011200A", "a multi-byte character": "19001011200ă",
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := ComputeControlDigit(bad); err == nil {
				t.Fatal("expected an error")
			}
		})
	}
}

// ---- Validate / IsValid ------------------------------------------------------------------

// The other languages reject non-strings here. A Go string is always a string,
// so these three check the closest thing: the empty string, the zero value.
func TestRejectsEmptyString(t *testing.T) {
	for _, fn := range []string{"Validate", "IsValid", "Parse"} {
		t.Run(fn, func(t *testing.T) {
			switch fn {
			case "Validate":
				if ErrorCode(Validate("")) != InvalidLength {
					t.Fatal("expected INVALID_LENGTH")
				}
			case "IsValid":
				if IsValid("") {
					t.Fatal("expected false")
				}
			default:
				if _, err := Parse(""); err == nil {
					t.Fatal("expected an error")
				}
			}
		})
	}
}

func TestResultHasCodeAndMessage(t *testing.T) {
	if err := ValidateAt("1900101120013", ref); err != nil {
		t.Fatal(err)
	}
	err := ValidateAt("1900101120014", ref)
	var v *ValidationError
	if !errors.As(err, &v) || v.Code != InvalidControlDigit || !strings.Contains(err.Error(), "control digit") {
		t.Fatal(err)
	}
}

func TestReferenceDateAcceptsTime(t *testing.T) {
	if !IsValidAt("5000229400502", time.Date(2026, 12, 1, 0, 0, 0, 0, time.UTC)) {
		t.Fatal("expected valid")
	}
}

// The other languages also accept a "YYYY-MM-DD" string and reject malformed ones.
// time.Time cannot be malformed, so these four check that only its calendar date
// (in its own location) counts.
func TestReferenceDateUsesOnlyTheCalendarDate(t *testing.T) {
	bucharest := time.FixedZone("EET", 2*60*60)
	for name, at := range map[string]time.Time{
		"midnight UTC":       time.Date(2026, 12, 1, 0, 0, 0, 0, time.UTC),
		"23:59 UTC":          time.Date(2026, 12, 1, 23, 59, 0, 0, time.UTC),
		"00:30 in Bucharest": time.Date(2026, 12, 1, 0, 30, 0, 0, bucharest), // still 30 November in UTC
		"23:59 in Bucharest": time.Date(2026, 12, 1, 23, 59, 0, 0, bucharest),
	} {
		t.Run(name, func(t *testing.T) {
			if age := mustParse(t, "2851231431232", at).Age; age != 40 {
				t.Fatal(age)
			}
			if ErrorCode(ValidateAt("5261202120014", at)) != FutureDate {
				t.Fatal("expected FUTURE_DATE")
			}
		})
	}
}

func TestDefaultReferenceDateIsToday(t *testing.T) {
	if !IsValid(mustGenerate(t)) {
		t.Fatal("expected valid")
	}
}

// ---- Parse ------------------------------------------------------------------------------

func TestParseReturnsEveryComponent(t *testing.T) {
	info := mustParse(t, "2851231431232", ref)
	want43, _ := GetCounty("43")
	if info.CNP != "2851231431232" || info.Sex != Female || iso(info.BirthDate) != "1985-12-31" || info.Age != 40 ||
		info.CenturyInferred || info.Resident || info.County != want43 || info.County.Name != "București, Sectorul 3" ||
		info.Sequence != 123 || info.ControlDigit != 2 {
		t.Fatalf("%+v", info)
	}
}

func TestAgeAroundTheBirthday(t *testing.T) {
	if a := mustParse(t, "1900101120013", date(2026, 12, 31)).Age; a != 36 {
		t.Fatal(a)
	}
	if a := mustParse(t, "1900101120013", date(2027, 1, 1)).Age; a != 37 {
		t.Fatal(a)
	}
}

func TestNationalCode70(t *testing.T) {
	c := mustParse(t, "6240615700018", ref).County
	if c.Code != "70" || c.Type != TypeNational || c.ISO3166_2 != "" {
		t.Fatalf("%+v", c)
	}
}

func TestParseResultIsAValue(t *testing.T) {
	info := mustParse(t, "1900101120013", ref)
	info.Sex = Female                                   // changing our copy...
	if mustParse(t, "1900101120013", ref).Sex != Male { // ...does not change the next result
		t.Fatal("parse results share state")
	}
}

// ---- counties -------------------------------------------------------------------------------

func TestCountyTable(t *testing.T) {
	all := Counties()
	real := 0
	for _, c := range all {
		if c.Type == TypeCounty {
			real++
		}
	}
	c47, _ := GetCounty("47")
	_, ok99 := GetCounty("99")
	if len(all) != 51 || real != 41 || iso(c47.ValidUntil) != "1979-08-03" || ok99 {
		t.Fatal(len(all), real, c47, ok99)
	}
}

func TestCountyTableCannotBeModified(t *testing.T) {
	all := Counties()
	all[0].Name = "x"                 // a copy...
	if Counties()[0].Name != "Alba" { // ...the table itself is untouched
		t.Fatal("Counties() exposes the internal table")
	}
}

// ---- Generate ---------------------------------------------------------------------------------

func TestGenerateProperty(t *testing.T) {
	rng := seeded(42)
	for i := 0; i < 5000; i++ {
		resident := i%4 == 0
		sex := Male
		if i%2 == 1 {
			sex = Female
		}
		maxAge := 120
		opts := []Option{WithSex(sex), WithReferenceDate(ref), WithRand(rng)}
		if resident {
			maxAge = 99
			opts = append(opts, WithResident())
		}
		opts = append(opts, WithAgeRange(0, maxAge))
		info := mustParse(t, mustGenerate(t, opts...), ref)
		if info.Sex != sex || info.Resident != resident || info.County.Code == "70" {
			t.Fatalf("%+v", info)
		}
	}
}

func TestGenerateIsReproducibleWithASeed(t *testing.T) {
	run := func() [3]string {
		rng := seeded(7)
		var out [3]string
		for i := range out {
			out[i] = mustGenerate(t, WithReferenceDate(ref), WithRand(rng))
		}
		return out
	}
	if a, b := run(), run(); a != b {
		t.Fatal(a, b)
	}
}

func TestGenerateExactOptions(t *testing.T) {
	c := mustGenerate(t, WithSex(Female), WithBirthDate(date(2000, 2, 29)), WithCounty("12"), WithSequence(7), WithReferenceDate(ref))
	if c[:12] != "600022912007" || iso(mustParse(t, c, ref).BirthDate) != "2000-02-29" {
		t.Fatal(c)
	}
}

func TestGenerateAgeRange(t *testing.T) {
	rng := seeded(7)
	for i := 0; i < 1000; i++ {
		if a := mustParse(t, mustGenerate(t, WithAgeRange(18, 25), WithReferenceDate(ref), WithRand(rng)), ref).Age; a < 18 || a > 25 {
			t.Fatal(a)
		}
	}
}

func TestGenerateCenturyDigit(t *testing.T) {
	for _, c := range []struct {
		name     string
		sex      Sex
		year     int
		resident bool
		first    byte
	}{
		{"male 1850", Male, 1850, false, '3'},
		{"female 1950", Female, 1950, false, '2'},
		{"male 2010", Male, 2010, false, '5'},
		{"female resident 2010", Female, 2010, true, '8'},
	} {
		t.Run(c.name, func(t *testing.T) {
			opts := []Option{WithSex(c.sex), WithBirthDate(date(c.year, 6, 1)), WithReferenceDate(ref)}
			if c.resident {
				opts = append(opts, WithResident())
			}
			if got := mustGenerate(t, opts...)[0]; got != c.first {
				t.Fatalf("got %c", got)
			}
		})
	}
}

func TestGenerateDefunctSectors(t *testing.T) {
	if !IsValidAt(mustGenerate(t, WithBirthDate(date(1979, 8, 3)), WithCounty("48"), WithReferenceDate(ref)), ref) {
		t.Fatal("expected valid")
	}
	// Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
	rng := seeded(3)
	for i := 0; i < 200; i++ {
		if !IsValidAt(mustGenerate(t, WithCounty("47"), WithReferenceDate(ref), WithRand(rng)), ref) {
			t.Fatal("expected valid")
		}
	}
	expectError(t, "could not generate", WithCounty("47"), WithAgeRange(0, 30), WithReferenceDate(ref))
	expectError(t, "1979-08-03", WithBirthDate(date(1979, 8, 4)), WithCounty("47"), WithReferenceDate(ref))
}

func TestGenerateRefusesResidentDatesThatCannotRoundTrip(t *testing.T) {
	// The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
	expectError(t, "2020-01-01", WithResident(), WithBirthDate(date(1920, 1, 1)), WithReferenceDate(ref))
	expectError(t, "2020-01-01", WithResident(), WithBirthDate(date(1920, 1, 1)), WithCounty("47"), WithReferenceDate(ref))
}

func TestGenerateRejectsBadOptions(t *testing.T) {
	for name, opts := range map[string][]Option{
		"unknown county":                  {WithCounty("99")},
		"sequence 0":                      {WithSequence(0)},
		"sequence 1000":                   {WithSequence(1000)},
		"min age above max age":           {WithAgeRange(30, 20)},
		"birth date after reference date": {WithBirthDate(date(2030, 1, 1)), WithReferenceDate(ref)},
		"birth year before 1800":          {WithBirthDate(date(1799, 12, 31)), WithReferenceDate(date(1850, 1, 1))},
		"unknown sex":                     {WithSex(Sex(5))},
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := Generate(opts...); err == nil {
				t.Fatal("expected an error")
			}
		})
	}
}
