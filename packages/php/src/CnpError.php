<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

/**
 * Machine-readable reason a CNP was rejected. The checks run in this order.
 * The backing value is the same string used by every language package.
 */
enum CnpError: string
{
    case NotAString = 'NOT_A_STRING';
    case InvalidLength = 'INVALID_LENGTH';
    case NonDigit = 'NON_DIGIT';
    case InvalidSexDigit = 'INVALID_SEX_DIGIT';
    case NifNotCnp = 'NIF_NOT_CNP';
    case InvalidDate = 'INVALID_DATE';
    case FutureDate = 'FUTURE_DATE';
    case InvalidCounty = 'INVALID_COUNTY';
    case CountyNotValidForDate = 'COUNTY_NOT_VALID_FOR_DATE';
    case InvalidSequence = 'INVALID_SEQUENCE';
    case InvalidControlDigit = 'INVALID_CONTROL_DIGIT';

    public function message(): string
    {
        return match ($this) {
            self::NotAString => 'A CNP must be passed as a string.',
            self::InvalidLength => 'A CNP has exactly 13 digits.',
            self::NonDigit => 'A CNP contains only the digits 0-9 (no spaces or separators).',
            self::InvalidSexDigit => 'The first digit (S) must be between 1 and 8.',
            self::NifNotCnp => 'A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.',
            self::InvalidDate => 'Digits 2-7 (YYMMDD) are not a real calendar date.',
            self::FutureDate => 'The birth date is in the future.',
            self::InvalidCounty => 'Digits 8-9 (JJ) are not a known county code.',
            self::CountyNotValidForDate => 'This county code was no longer in use on the encoded birth date.',
            self::InvalidSequence => 'Digits 10-12 (NNN) must be between 001 and 999.',
            self::InvalidControlDigit => 'The control digit (last digit) does not match.',
        };
    }
}
