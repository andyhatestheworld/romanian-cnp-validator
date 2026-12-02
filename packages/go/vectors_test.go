package cnp

import (
	"encoding/json"
	"os"
	"testing"
	"time"
)

// Runs the shared test vectors from spec/test-vectors.json.

type vectors struct {
	ReferenceDate string `json:"referenceDate"`
	Valid         []struct {
		CNP         string `json:"cnp"`
		Description string `json:"description"`
		Expected    struct {
			Sex             string `json:"sex"`
			BirthDate       string `json:"birthDate"`
			CenturyInferred bool   `json:"centuryInferred"`
			Resident        bool   `json:"resident"`
			CountyCode      string `json:"countyCode"`
			Sequence        int    `json:"sequence"`
		} `json:"expected"`
	} `json:"valid"`
	Invalid []struct {
		CNP         string `json:"cnp"`
		Description string `json:"description"`
		Error       Code   `json:"error"`
	} `json:"invalid"`
}

func loadVectors(t *testing.T) (vectors, time.Time) {
	t.Helper()
	raw, err := os.ReadFile("../../spec/test-vectors.json")
	if err != nil {
		t.Fatal(err)
	}
	var v vectors
	if err := json.Unmarshal(raw, &v); err != nil {
		t.Fatal(err)
	}
	ref, err := time.Parse("2006-01-02", v.ReferenceDate)
	if err != nil {
		t.Fatal(err)
	}
	return v, ref
}

func TestVectorsValid(t *testing.T) {
	v, ref := loadVectors(t)
	for _, c := range v.Valid {
		t.Run(c.CNP+" "+c.Description, func(t *testing.T) {
			if err := ValidateAt(c.CNP, ref); err != nil {
				t.Fatalf("expected valid, got %v", err)
			}
			if !IsValidAt(c.CNP, ref) {
				t.Fatal("IsValidAt returned false")
			}
			info, err := ParseAt(c.CNP, ref)
			if err != nil {
				t.Fatal(err)
			}
			e := c.Expected
			got := [...]any{info.Sex.String(), iso(info.BirthDate), info.CenturyInferred, info.Resident, info.County.Code, info.Sequence}
			want := [...]any{e.Sex, e.BirthDate, e.CenturyInferred, e.Resident, e.CountyCode, e.Sequence}
			if got != want {
				t.Fatalf("got %v, want %v", got, want)
			}
		})
	}
}

func TestVectorsInvalid(t *testing.T) {
	v, ref := loadVectors(t)
	for _, c := range v.Invalid {
		t.Run(c.CNP+" "+c.Description, func(t *testing.T) {
			err := ValidateAt(c.CNP, ref)
			if ErrorCode(err) != c.Error {
				t.Fatalf("got %v, want %s", err, c.Error)
			}
			if IsValidAt(c.CNP, ref) {
				t.Fatal("IsValidAt returned true")
			}
			if _, err := ParseAt(c.CNP, ref); err == nil {
				t.Fatal("ParseAt returned no error")
			}
		})
	}
}
