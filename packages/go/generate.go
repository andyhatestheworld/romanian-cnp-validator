package cnp

import (
	"errors"
	"fmt"
	"math/rand/v2"
	"time"
)

const maxAttempts = 1000

var minBirth = date(1800, 1, 1)

type options struct {
	sex       Sex
	birthDate time.Time
	minAge    int
	maxAge    int
	county    string
	resident  bool
	sequence  int
	reference time.Time
	rng       *rand.Rand
}

// Option configures [Generate].
type Option func(*options)

// WithSex fixes the sex (Male or Female). The default is random.
func WithSex(s Sex) Option { return func(o *options) { o.sex = s } }

// WithBirthDate fixes the birth date; only its calendar date is used. It overrides WithAgeRange.
func WithBirthDate(t time.Time) Option { return func(o *options) { o.birthDate = dateOnly(t) } }

// WithAgeRange limits the age in full years at the reference date. The default is 0 to 100.
func WithAgeRange(minAge, maxAge int) Option {
	return func(o *options) { o.minAge, o.maxAge = minAge, maxAge }
}

// WithCounty fixes the two-digit JJ code, e.g. "12" for Cluj. The default is a random
// code that is valid for the birth date (never "70").
func WithCounty(code string) Option { return func(o *options) { o.county = code } }

// WithResident generates a foreign-resident CNP (S = 7/8).
func WithResident() Option { return func(o *options) { o.resident = true } }

// WithSequence fixes NNN (1 to 999). The default is random.
func WithSequence(n int) Option { return func(o *options) { o.sequence = n } }

// WithReferenceDate sets the "today" used for ages. The default is today.
func WithReferenceDate(t time.Time) Option { return func(o *options) { o.reference = dateOnly(t) } }

// WithRand sets the source of randomness, e.g. rand.New(rand.NewPCG(seed, seed))
// for reproducible mock data. The default is the global math/rand/v2 source.
func WithRand(r *rand.Rand) Option { return func(o *options) { o.rng = r } }

// Generate builds a valid CNP from preferences. Everything you do not set is random.
//
// Generated numbers are structurally valid and may belong to a real person:
// use them for tests and mock data only.
func Generate(opts ...Option) (string, error) {
	o := options{minAge: 0, maxAge: 100, sequence: -1, reference: dateOnly(time.Now())}
	for _, opt := range opts {
		opt(&o)
	}
	intN := rand.IntN
	if o.rng != nil {
		intN = o.rng.IntN
	}

	switch o.sex {
	case SexAny:
		o.sex = Male
		if intN(2) == 1 {
			o.sex = Female
		}
	case Male, Female:
	default:
		return "", fmt.Errorf("sex must be Male, Female or SexAny, got %d", int(o.sex))
	}
	if o.minAge < 0 || o.minAge > 300 {
		return "", fmt.Errorf("minAge must be an integer between 0 and 300, got %d", o.minAge)
	}
	if o.maxAge < o.minAge || o.maxAge > 300 {
		return "", fmt.Errorf("maxAge must be an integer between %d and 300, got %d", o.minAge, o.maxAge)
	}
	if o.sequence != -1 && (o.sequence < 1 || o.sequence > 999) {
		return "", fmt.Errorf("sequence must be an integer between 1 and 999, got %d", o.sequence)
	}

	var fixedCounty *County
	if o.county != "" {
		c, ok := countyByCode[o.county]
		if !ok {
			return "", fmt.Errorf("unknown county code %q", o.county)
		}
		fixedCounty = &c
	}

	fixedDate := !o.birthDate.IsZero()
	if fixedDate && o.birthDate.After(o.reference) {
		return "", errors.New("birth date is after the reference date")
	}

	// Some combinations only fit some dates (foreign residents carry no century,
	// sectors 47/48 stopped in 1979): random dates are simply drawn again.
	for attempt := 0; attempt < maxAttempts; attempt++ {
		birth := o.birthDate
		if !fixedDate {
			var err error
			if birth, err = randomBirthDate(o.reference, o.minAge, o.maxAge, intN); err != nil {
				return "", err
			}
		}
		s, err := sexDigit(o.sex, birth.Year(), o.resident)
		if err != nil {
			return "", err
		}

		if o.resident {
			if inferred := inferResidentYear(birth.Year()%100, int(birth.Month()), birth.Day(), o.reference); inferred != birth.Year() {
				if !fixedDate {
					continue
				}
				return "", fmt.Errorf("foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates "+
					"from the last 100 years can be represented: %s would read back as %04d-%02d-%02d",
					iso(birth), inferred, int(birth.Month()), birth.Day())
			}
		}

		var jj County
		if fixedCounty != nil {
			jj = *fixedCounty
		} else {
			eligible := make([]County, 0, len(counties))
			for _, c := range counties {
				if c.Code != "70" && validFor(c, birth) {
					eligible = append(eligible, c)
				}
			}
			jj = eligible[intN(len(eligible))]
		}
		if !validFor(jj, birth) {
			if !fixedDate {
				continue // random date too recent for this county: draw another one
			}
			return "", fmt.Errorf("county code %s (%s) is only valid for births up to %s", jj.Code, jj.Name, iso(jj.ValidUntil))
		}

		nnn := o.sequence
		if nnn == -1 {
			nnn = 1 + intN(999)
		}
		first12 := fmt.Sprintf("%d%02d%02d%02d%s%03d", s, birth.Year()%100, int(birth.Month()), birth.Day(), jj.Code, nnn)
		c, _ := ComputeControlDigit(first12)
		result := first12 + string(rune('0'+c))

		// Safety net: never hand out a number that our own validator rejects.
		if info, err := ParseAt(result, o.reference); err != nil || !info.BirthDate.Equal(birth) {
			panic("cnp: internal error: generated an invalid CNP (" + result + "); please report this")
		}
		return result, nil
	}
	return "", errors.New("could not generate a CNP that fits the requested age range, county and resident status")
}

func sexDigit(sex Sex, year int, resident bool) (int, error) {
	offset := 1
	if sex == Female {
		offset = 2
	}
	switch {
	case resident:
		return 6 + offset, nil
	case year >= 1800 && year <= 1899:
		return 2 + offset, nil
	case year >= 1900 && year <= 1999:
		return offset, nil
	case year >= 2000 && year <= 2099:
		return 4 + offset, nil
	}
	return 0, fmt.Errorf("a CNP can only encode birth years 1800-2099, got %d", year)
}

// randomBirthDate draws a birth date whose age at ref is within [minAge, maxAge].
func randomBirthDate(ref time.Time, minAge, maxAge int, intN func(int) int) (time.Time, error) {
	latest := minusYears(ref, minAge)
	earliest := minusYears(ref, maxAge+1).AddDate(0, 0, 1)
	if earliest.Before(minBirth) {
		earliest = minBirth
	}
	if earliest.After(latest) {
		return time.Time{}, errors.New("no birth date in 1800-01-01 or later fits the requested age range")
	}
	// Unix seconds, not time.Duration: a Duration overflows past ~292 years.
	days := int((latest.Unix() - earliest.Unix()) / 86400)
	return earliest.AddDate(0, 0, intN(days+1)), nil
}
