// AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand.
window.CNP_TEST_VECTORS = {
  "$comment": "Shared test vectors. Every language package MUST pass all of them. Dates are evaluated against referenceDate.",
  "referenceDate": "2026-12-01",
  "valid": [
    {
      "cnp": "1900101120013",
      "description": "S=1: male born 1900-1999",
      "expected": {
        "sex": "male",
        "birthDate": "1990-01-01",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "12",
        "sequence": 1
      }
    },
    {
      "cnp": "2851231431232",
      "description": "S=2: female, 31 Dec 1985, Bucharest Sector 3",
      "expected": {
        "sex": "female",
        "birthDate": "1985-12-31",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "43",
        "sequence": 123
      }
    },
    {
      "cnp": "3800504010011",
      "description": "S=3: male born in the 1800s",
      "expected": {
        "sex": "male",
        "birthDate": "1880-05-04",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "01",
        "sequence": 1
      }
    },
    {
      "cnp": "4991231529990",
      "description": "S=4: female born in the 1800s, Giurgiu",
      "expected": {
        "sex": "female",
        "birthDate": "1899-12-31",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "52",
        "sequence": 999
      }
    },
    {
      "cnp": "5000229400502",
      "description": "S=5: male, leap day 2000 (2000 IS a leap year)",
      "expected": {
        "sex": "male",
        "birthDate": "2000-02-29",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "40",
        "sequence": 50
      }
    },
    {
      "cnp": "6240615700018",
      "description": "S=6: female, county code 70 (SIIEASC, 2024+)",
      "expected": {
        "sex": "female",
        "birthDate": "2024-06-15",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "70",
        "sequence": 1
      }
    },
    {
      "cnp": "1600801700012",
      "description": "code 70 accepted for older birth dates too (re-issued CNPs)",
      "expected": {
        "sex": "male",
        "birthDate": "1960-08-01",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "70",
        "sequence": 1
      }
    },
    {
      "cnp": "1790803470015",
      "description": "Sector 7 (defunct) - born before 4 Aug 1979",
      "expected": {
        "sex": "male",
        "birthDate": "1979-08-03",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "47",
        "sequence": 1
      }
    },
    {
      "cnp": "2700101480028",
      "description": "Sector 8 (defunct) - born before 4 Aug 1979",
      "expected": {
        "sex": "female",
        "birthDate": "1970-01-01",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "48",
        "sequence": 2
      }
    },
    {
      "cnp": "7850305123450",
      "description": "S=7: male foreign resident, century inferred (2085 is future -> 1985)",
      "expected": {
        "sex": "male",
        "birthDate": "1985-03-05",
        "centuryInferred": true,
        "resident": true,
        "countyCode": "12",
        "sequence": 345
      }
    },
    {
      "cnp": "8100710400019",
      "description": "S=8: female foreign resident, century inferred (2010 is past -> 2010)",
      "expected": {
        "sex": "female",
        "birthDate": "2010-07-10",
        "centuryInferred": true,
        "resident": true,
        "countyCode": "40",
        "sequence": 1
      }
    },
    {
      "cnp": "8261202400017",
      "description": "S=8: resident, 2026-12-02 would be after referenceDate -> previous century (1926)",
      "expected": {
        "sex": "female",
        "birthDate": "1926-12-02",
        "centuryInferred": true,
        "resident": true,
        "countyCode": "40",
        "sequence": 1
      }
    },
    {
      "cnp": "8261201400014",
      "description": "S=8: resident, same day as referenceDate -> current century",
      "expected": {
        "sex": "female",
        "birthDate": "2026-12-01",
        "centuryInferred": true,
        "resident": true,
        "countyCode": "40",
        "sequence": 1
      }
    },
    {
      "cnp": "1900101120031",
      "description": "control digit edge case: remainder 10 becomes 1",
      "expected": {
        "sex": "male",
        "birthDate": "1990-01-01",
        "centuryInferred": false,
        "resident": false,
        "countyCode": "12",
        "sequence": 3
      }
    }
  ],
  "invalid": [
    {
      "cnp": "",
      "description": "empty string",
      "error": "INVALID_LENGTH"
    },
    {
      "cnp": "190010112001",
      "description": "12 digits",
      "error": "INVALID_LENGTH"
    },
    {
      "cnp": "19001011200130",
      "description": "14 digits",
      "error": "INVALID_LENGTH"
    },
    {
      "cnp": " 900101120013",
      "description": "leading whitespace is not trimmed",
      "error": "NON_DIGIT"
    },
    {
      "cnp": "19001011200A1",
      "description": "letter inside",
      "error": "NON_DIGIT"
    },
    {
      "cnp": "1900-01-12001",
      "description": "separators are not accepted",
      "error": "NON_DIGIT"
    },
    {
      "cnp": "0900101120011",
      "description": "S=0 does not exist",
      "error": "INVALID_SEX_DIGIT"
    },
    {
      "cnp": "9900101120018",
      "description": "S=9 is an ANAF fiscal number (NIF), not a CNP",
      "error": "NIF_NOT_CNP"
    },
    {
      "cnp": "1901301120011",
      "description": "month 13",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "1900001120011",
      "description": "month 00",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "1900100120010",
      "description": "day 00",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "1900431120010",
      "description": "31 April",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "1000229120012",
      "description": "29 Feb 1900 (1900 is NOT a leap year)",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "3000229120016",
      "description": "29 Feb 1800 (1800 is NOT a leap year)",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "1900229120011",
      "description": "29 Feb 1990",
      "error": "INVALID_DATE"
    },
    {
      "cnp": "5270101120013",
      "description": "born 2027-01-01, after referenceDate",
      "error": "FUTURE_DATE"
    },
    {
      "cnp": "5261202120012",
      "description": "born the day after referenceDate",
      "error": "FUTURE_DATE"
    },
    {
      "cnp": "1900101000014",
      "description": "county 00",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1900101490018",
      "description": "county 49",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1900101500017",
      "description": "county 50",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1900101530019",
      "description": "county 53",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1900101690017",
      "description": "county 69",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1900101710013",
      "description": "county 71",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1900101990010",
      "description": "county 99",
      "error": "INVALID_COUNTY"
    },
    {
      "cnp": "1790804470018",
      "description": "Sector 7 after 4 Aug 1979",
      "error": "COUNTY_NOT_VALID_FOR_DATE"
    },
    {
      "cnp": "2850101480017",
      "description": "Sector 8 in 1985",
      "error": "COUNTY_NOT_VALID_FOR_DATE"
    },
    {
      "cnp": "1900101120005",
      "description": "sequence 000",
      "error": "INVALID_SEQUENCE"
    },
    {
      "cnp": "1900101120014",
      "description": "wrong control digit",
      "error": "INVALID_CONTROL_DIGIT"
    }
  ]
};
