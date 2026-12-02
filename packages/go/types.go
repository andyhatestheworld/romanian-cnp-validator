package cnp

import "time"

// Sex encoded in the first digit (S).
type Sex int

const (
	// SexAny means "random" in [WithSex]; it never appears in a parsed CNP.
	SexAny Sex = iota
	Male
	Female
)

func (s Sex) String() string {
	switch s {
	case Male:
		return "male"
	case Female:
		return "female"
	default:
		return "any"
	}
}

// CountyType says what a JJ code refers to.
type CountyType int

const (
	TypeCounty CountyType = iota
	TypeMunicipality
	TypeSector
	TypeNational
)

func (t CountyType) String() string {
	return [...]string{"county", "municipality", "sector", "national"}[t]
}

// County is one entry of the JJ (county) table.
type County struct {
	Code       string     // two-digit code, exactly as it appears in the CNP ("01", "41", "70")
	Name       string     // Romanian name with correct diacritics (UTF-8)
	ISO3166_2  string     // ISO 3166-2 subdivision code, "" for the national code 70
	Type       CountyType // what the code refers to
	ValidUntil time.Time  // last birth date (inclusive) for which the code can appear; zero = open-ended
}

// Info is everything a valid CNP encodes.
type Info struct {
	CNP             string
	Sex             Sex
	BirthDate       time.Time // midnight UTC
	Age             int       // full years at the reference date
	CenturyInferred bool      // true for foreign residents (S = 7/8): the century is not encoded, so the year is the most recent one not in the future
	Resident        bool      // true when S is 7 or 8 (foreign citizen residing in Romania)
	County          County
	Sequence        int // NNN, 1 to 999
	ControlDigit    int // C, 0 to 9
}

// Code is the machine-readable reason a CNP was rejected, shared by every
// language package. The checks run in this order.
type Code string

const (
	// NotAString exists for parity with the other packages; a Go string is
	// always a string, so this package never returns it.
	NotAString            Code = "NOT_A_STRING"
	InvalidLength         Code = "INVALID_LENGTH"
	NonDigit              Code = "NON_DIGIT"
	InvalidSexDigit       Code = "INVALID_SEX_DIGIT"
	NifNotCnp             Code = "NIF_NOT_CNP"
	InvalidDate           Code = "INVALID_DATE"
	FutureDate            Code = "FUTURE_DATE"
	InvalidCounty         Code = "INVALID_COUNTY"
	CountyNotValidForDate Code = "COUNTY_NOT_VALID_FOR_DATE"
	InvalidSequence       Code = "INVALID_SEQUENCE"
	InvalidControlDigit   Code = "INVALID_CONTROL_DIGIT"
)

var messages = map[Code]string{
	NotAString:            "A CNP must be passed as a string.",
	InvalidLength:         "A CNP has exactly 13 digits.",
	NonDigit:              "A CNP contains only the digits 0-9 (no spaces or separators).",
	InvalidSexDigit:       "The first digit (S) must be between 1 and 8.",
	NifNotCnp:             "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.",
	InvalidDate:           "Digits 2-7 (YYMMDD) are not a real calendar date.",
	FutureDate:            "The birth date is in the future.",
	InvalidCounty:         "Digits 8-9 (JJ) are not a known county code.",
	CountyNotValidForDate: "This county code was no longer in use on the encoded birth date.",
	InvalidSequence:       "Digits 10-12 (NNN) must be between 001 and 999.",
	InvalidControlDigit:   "The control digit (last digit) does not match.",
}

// Message is the human-readable explanation of the code.
func (c Code) Message() string { return messages[c] }

// ValidationError is returned by [Validate] and [Parse] for an invalid CNP.
// Use errors.As to get at the Code.
type ValidationError struct {
	Code Code
}

func (e *ValidationError) Error() string { return string(e.Code) + ": " + e.Code.Message() }
