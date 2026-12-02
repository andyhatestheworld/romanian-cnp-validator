// Package cnp validates, parses and generates Romanian personal numeric codes (CNP).
//
//	cnp.IsValid("1900101120013")            // true
//	err := cnp.Validate("9900101120011")     // *ValidationError with Code NifNotCnp
//	info, _ := cnp.Parse("1900101120013")    // info.County.Name == "Cluj"
//
// The functions ending in At take a reference date: the "today" used to reject
// future birth dates, compute ages and infer the century of foreign residents.
// Only its calendar date (in its own location) is used. The other functions use
// today's date in local time.
//
// Every rule is backed by an official source; see the repository README.
package cnp

import (
	"errors"
	"fmt"
	"time"
)

// ControlKey is the "magic number": the weights applied to the first 12 digits.
const ControlKey = "279146358279"

var countyByCode = func() map[string]County {
	m := make(map[string]County, len(counties))
	for _, c := range counties {
		m[c.Code] = c
	}
	return m
}()

// Counties returns a copy of the full JJ table.
func Counties() []County {
	return append([]County(nil), counties...)
}

// GetCounty looks up a JJ code ("01" to "52", "70").
func GetCounty(code string) (County, bool) {
	c, ok := countyByCode[code]
	return c, ok
}

// Validate returns nil for a valid CNP, or a *ValidationError explaining why it is not.
func Validate(cnp string) error { return ValidateAt(cnp, time.Now()) }

// ValidateAt is [Validate] against a reference date.
func ValidateAt(cnp string, reference time.Time) error {
	_, err := ParseAt(cnp, reference)
	return err
}

// IsValid reports whether cnp is a valid Romanian CNP.
func IsValid(cnp string) bool { return Validate(cnp) == nil }

// IsValidAt is [IsValid] against a reference date.
func IsValidAt(cnp string, reference time.Time) bool { return ValidateAt(cnp, reference) == nil }

// Parse returns everything a valid CNP encodes, or a *ValidationError.
func Parse(cnp string) (Info, error) { return ParseAt(cnp, time.Now()) }

// ComputeControlDigit returns the control digit (C) for the first 12 digits:
// multiply each digit by its weight in 279146358279, add everything up, take the
// remainder of the division by 11; a remainder of 10 becomes 1.
func ComputeControlDigit(first12 string) (int, error) {
	if len(first12) != 12 || !allDigits(first12) {
		return 0, errors.New("ComputeControlDigit expects exactly 12 digits")
	}
	sum := 0
	for i := 0; i < 12; i++ {
		sum += int(first12[i]-'0') * int(ControlKey[i]-'0')
	}
	if r := sum % 11; r != 10 {
		return r, nil
	}
	return 1, nil
}

// ErrorCode returns the Code of a *ValidationError, or "" for nil and other errors.
func ErrorCode(err error) Code {
	var v *ValidationError
	if errors.As(err, &v) {
		return v.Code
	}
	return ""
}

// ParseAt is [Parse] against a reference date.
func ParseAt(cnp string, reference time.Time) (Info, error) {
	fail := func(c Code) (Info, error) { return Info{}, &ValidationError{Code: c} }

	if len(cnp) != 13 {
		// len counts bytes; a multi-byte character can only make a 13-byte string
		// fail the digit check below, never pass it.
		return fail(InvalidLength)
	}
	if !allDigits(cnp) {
		return fail(NonDigit)
	}

	ref := dateOnly(reference)
	s := cnp[0]
	if s == '9' {
		return fail(NifNotCnp)
	}
	if s == '0' {
		return fail(InvalidSexDigit)
	}

	resident := s == '7' || s == '8'
	sex := Female
	if (s-'0')%2 == 1 {
		sex = Male
	}
	yy, month, day := twoDigits(cnp, 1), twoDigits(cnp, 3), twoDigits(cnp, 5)
	var year int
	switch {
	case resident:
		year = inferResidentYear(yy, month, day, ref)
	case s == '1' || s == '2':
		year = 1900 + yy
	case s == '3' || s == '4':
		year = 1800 + yy
	default:
		year = 2000 + yy
	}

	if !isRealDate(year, month, day) {
		return fail(InvalidDate)
	}
	birth := date(year, month, day)
	if birth.After(ref) {
		return fail(FutureDate)
	}

	county, ok := countyByCode[cnp[7:9]]
	if !ok {
		return fail(InvalidCounty)
	}
	if !validFor(county, birth) {
		return fail(CountyNotValidForDate)
	}

	sequence := int(cnp[9]-'0')*100 + twoDigits(cnp, 10)
	if sequence == 0 {
		return fail(InvalidSequence)
	}

	control := int(cnp[12] - '0')
	if c, _ := ComputeControlDigit(cnp[:12]); c != control {
		return fail(InvalidControlDigit)
	}

	return Info{
		CNP:             cnp,
		Sex:             sex,
		BirthDate:       birth,
		Age:             ageAt(birth, ref),
		CenturyInferred: resident,
		Resident:        resident,
		County:          county,
		Sequence:        sequence,
		ControlDigit:    control,
	}, nil
}

// inferResidentYear resolves the full year for foreign residents (S = 7/8), whose
// CNP carries no century: the most recent year ending in yy that does not put the
// birth date after ref.
func inferResidentYear(yy, month, day int, ref time.Time) int {
	base := ref.Year() - ref.Year()%100
	for _, year := range []int{base + yy, base - 100 + yy} {
		if isRealDate(year, month, day) && !date(year, month, day).After(ref) {
			return year
		}
	}
	// Not a real date in either century (e.g. 31 February): the date check reports it.
	return base - 100 + yy
}

// ---- dates -------------------------------------------------------------------

func date(y, m, d int) time.Time { return time.Date(y, time.Month(m), d, 0, 0, 0, 0, time.UTC) }

// dateOnly keeps the calendar date of t as seen in t's own location.
func dateOnly(t time.Time) time.Time { return date(t.Year(), int(t.Month()), t.Day()) }

func isRealDate(y, m, d int) bool {
	if m < 1 || m > 12 || d < 1 {
		return false
	}
	return d <= date(y, m+1, 0).Day() // day 0 of the next month = last day of this one
}

func ageAt(birth, ref time.Time) int {
	age := ref.Year() - birth.Year()
	if int(ref.Month())*100+ref.Day() < int(birth.Month())*100+birth.Day() {
		age--
	}
	return age
}

// minusYears is the same calendar day `years` earlier; 29 February falls back to 28 February.
func minusYears(t time.Time, years int) time.Time {
	y := t.Year() - years
	d := t.Day()
	if last := date(y, int(t.Month())+1, 0).Day(); d > last {
		d = last
	}
	return date(y, int(t.Month()), d)
}

func validFor(c County, birth time.Time) bool {
	return c.ValidUntil.IsZero() || !birth.After(c.ValidUntil)
}

func allDigits(s string) bool {
	for i := 0; i < len(s); i++ {
		if s[i] < '0' || s[i] > '9' {
			return false
		}
	}
	return true
}

func twoDigits(s string, i int) int { return int(s[i]-'0')*10 + int(s[i+1]-'0') }

func iso(t time.Time) string { return fmt.Sprintf("%04d-%02d-%02d", t.Year(), int(t.Month()), t.Day()) }
