<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

use DateTimeImmutable;
use DateTimeInterface;
use InvalidArgumentException;
use LogicException;
use Random\Randomizer;
use TypeError;

/**
 * Validate, parse and generate Romanian personal numeric codes (CNP).
 *
 * Every method accepts an optional $referenceDate (a DateTimeInterface or a
 * YYYY-MM-DD string): the "today" used to reject future birth dates, compute
 * ages and infer the century of foreign residents. It defaults to today.
 */
final class Cnp
{
    /** The "magic number": weights applied to the first 12 digits. */
    public const CONTROL_KEY = '279146358279';

    private const CENTURY_BY_S = ['1' => 1900, '2' => 1900, '3' => 1800, '4' => 1800, '5' => 2000, '6' => 2000];
    private const MIN_BIRTH = '1800-01-01';
    private const MAX_ATTEMPTS = 1000;

    /** @var array<string, County>|null */
    private static ?array $countyByCode = null;

    private function __construct()
    {
    }

    /** Full validation with a machine-readable reason on failure. */
    public static function validate(mixed $cnp, DateTimeInterface|string|null $referenceDate = null): ValidationResult
    {
        $result = self::analyze($cnp, $referenceDate);
        if ($result instanceof CnpError) {
            return new ValidationResult(false, $result, $result->message());
        }

        return new ValidationResult(true);
    }

    /** True when $cnp is a valid Romanian CNP. */
    public static function isValid(mixed $cnp, DateTimeInterface|string|null $referenceDate = null): bool
    {
        return self::analyze($cnp, $referenceDate) instanceof CnpInfo;
    }

    /** Extracts everything a valid CNP encodes. Returns null when the CNP is invalid (use validate() to learn why). */
    public static function parse(mixed $cnp, DateTimeInterface|string|null $referenceDate = null): ?CnpInfo
    {
        $result = self::analyze($cnp, $referenceDate);

        return $result instanceof CnpInfo ? $result : null;
    }

    /**
     * Computes the control digit (C) for the first 12 digits of a CNP:
     * multiply each digit by its weight in 279146358279, add everything up,
     * take the remainder of the division by 11; a remainder of 10 becomes 1.
     */
    public static function computeControlDigit(mixed $first12): int
    {
        if (!is_string($first12) || preg_match('/^\d{12}$/D', $first12) !== 1) {
            throw new TypeError('computeControlDigit expects exactly 12 digits as a string');
        }
        $sum = 0;
        for ($i = 0; $i < 12; $i++) {
            $sum += (int) $first12[$i] * (int) self::CONTROL_KEY[$i];
        }
        $remainder = $sum % 11;

        return $remainder === 10 ? 1 : $remainder;
    }

    /** Looks up a JJ code ("01" to "52", "70"). Returns null for unknown codes. */
    public static function getCounty(string $code): ?County
    {
        if (self::$countyByCode === null) {
            self::$countyByCode = [];
            foreach (CountyTable::all() as $county) {
                self::$countyByCode[$county->code] = $county;
            }
        }

        return self::$countyByCode[$code] ?? null;
    }

    /** @return list<County> The full JJ table. */
    public static function counties(): array
    {
        return CountyTable::all();
    }

    /**
     * Builds a valid CNP from preferences. Every argument you leave out is random.
     *
     * - $birthDate overrides $minAge / $maxAge (ages in full years at $referenceDate).
     * - $county is a two-digit JJ code; by default a random code valid for the birth date is used (never "70").
     * - $resident = true produces a foreign-resident CNP (S = 7/8).
     * - Pass new Randomizer(new \Random\Engine\Mt19937($seed)) for reproducible mock data.
     *
     * Generated numbers are structurally valid and may belong to a real person:
     * use them for tests and mock data only.
     *
     * @throws InvalidArgumentException when the options are invalid or contradictory
     */
    public static function generate(
        Sex|string|null $sex = null,
        DateTimeInterface|string|null $birthDate = null,
        int $minAge = 0,
        int $maxAge = 100,
        ?string $county = null,
        bool $resident = false,
        ?int $sequence = null,
        DateTimeInterface|string|null $referenceDate = null,
        ?Randomizer $random = null,
    ): string {
        $random ??= new Randomizer();
        $ref = Dates::fromInput($referenceDate, 'referenceDate');

        if ($sex === null) {
            $sex = $random->getInt(0, 1) === 0 ? Sex::Male : Sex::Female;
        } elseif (is_string($sex)) {
            $sex = Sex::tryFrom($sex) ?? throw new InvalidArgumentException("sex must be \"male\" or \"female\", got \"{$sex}\"");
        }

        self::checkInt($minAge, 0, 300, 'minAge');
        self::checkInt($maxAge, $minAge, 300, 'maxAge');
        if ($sequence !== null) {
            self::checkInt($sequence, 1, 999, 'sequence');
        }

        $fixedCounty = null;
        if ($county !== null) {
            $fixedCounty = self::getCounty($county) ?? throw new InvalidArgumentException("Unknown county code \"{$county}\"");
        }

        $fixedDate = $birthDate !== null ? Dates::fromInput($birthDate, 'birthDate') : null;
        if ($fixedDate !== null && $fixedDate > $ref) {
            throw new InvalidArgumentException('birthDate is after referenceDate');
        }

        // Foreign residents (S = 7/8) carry no century, so only birth dates whose year
        // is inferred correctly are usable; for random dates we simply draw again.
        for ($attempt = 0; $attempt < self::MAX_ATTEMPTS; $attempt++) {
            $birth = $fixedDate ?? self::randomBirthDate($ref, $minAge, $maxAge, $random);
            $year = (int) $birth->format('Y');
            $s = self::sexDigit($sex, $year, $resident);

            if ($resident) {
                $inferredYear = self::inferResidentYear($year % 100, (int) $birth->format('n'), (int) $birth->format('j'), $ref);
                if ($inferredYear !== $year) {
                    if ($fixedDate === null) {
                        continue;
                    }
                    throw new InvalidArgumentException(sprintf(
                        'Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates '
                        . 'from the last 100 years can be represented: %s would read back as %04d-%s.',
                        $birth->format('Y-m-d'),
                        $inferredYear,
                        $birth->format('m-d'),
                    ));
                }
            }

            if ($fixedCounty !== null) {
                $jj = $fixedCounty;
            } else {
                $eligible = array_values(array_filter(
                    CountyTable::all(),
                    static fn (County $c): bool => $c->code !== '70' && ($c->validUntil === null || $birth <= $c->validUntil),
                ));
                $jj = $eligible[$random->getInt(0, count($eligible) - 1)];
            }
            if ($jj->validUntil !== null && $birth > $jj->validUntil) {
                if ($fixedDate === null) {
                    continue; // random date too recent for this county: draw another one
                }
                throw new InvalidArgumentException(sprintf(
                    'County code %s (%s) is only valid for births up to %s',
                    $jj->code,
                    $jj->name,
                    $jj->validUntil->format('Y-m-d'),
                ));
            }

            $nnn = $sequence ?? $random->getInt(1, 999);
            $first12 = sprintf('%d%02d%s%s%03d', $s, $year % 100, $birth->format('md'), $jj->code, $nnn);
            $cnp = $first12 . self::computeControlDigit($first12);

            // Safety net: never hand out a number that our own validator rejects.
            $info = self::parse($cnp, $ref);
            if ($info === null || $info->birthDate != $birth) {
                throw new LogicException("Internal error: generated an invalid CNP ({$cnp}). Please report this.");
            }

            return $cnp;
        }

        throw new InvalidArgumentException('Could not generate a CNP that fits the requested age range, county and resident status');
    }

    private static function analyze(mixed $cnp, DateTimeInterface|string|null $referenceDate): CnpError|CnpInfo
    {
        if (!is_string($cnp)) {
            return CnpError::NotAString;
        }
        if (strlen($cnp) !== 13) {
            return CnpError::InvalidLength;
        }
        if (preg_match('/^\d{13}$/D', $cnp) !== 1) {
            return CnpError::NonDigit;
        }

        $ref = Dates::fromInput($referenceDate, 'referenceDate');
        $s = $cnp[0];
        if ($s === '9') {
            return CnpError::NifNotCnp;
        }
        if ($s === '0') {
            return CnpError::InvalidSexDigit;
        }

        $resident = $s === '7' || $s === '8';
        $sex = ((int) $s) % 2 === 1 ? Sex::Male : Sex::Female;
        $yy = (int) substr($cnp, 1, 2);
        $month = (int) substr($cnp, 3, 2);
        $day = (int) substr($cnp, 5, 2);
        $year = $resident ? self::inferResidentYear($yy, $month, $day, $ref) : self::CENTURY_BY_S[$s] + $yy;

        if (!Dates::isRealDate($year, $month, $day)) {
            return CnpError::InvalidDate;
        }
        $birth = Dates::make($year, $month, $day);
        if ($birth > $ref) {
            return CnpError::FutureDate;
        }

        $county = self::getCounty(substr($cnp, 7, 2));
        if ($county === null) {
            return CnpError::InvalidCounty;
        }
        if ($county->validUntil !== null && $birth > $county->validUntil) {
            return CnpError::CountyNotValidForDate;
        }

        $sequence = (int) substr($cnp, 9, 3);
        if ($sequence === 0) {
            return CnpError::InvalidSequence;
        }

        $controlDigit = (int) $cnp[12];
        if (self::computeControlDigit(substr($cnp, 0, 12)) !== $controlDigit) {
            return CnpError::InvalidControlDigit;
        }

        return new CnpInfo(
            cnp: $cnp,
            sex: $sex,
            birthDate: $birth,
            age: Dates::ageAt($birth, $ref),
            centuryInferred: $resident,
            resident: $resident,
            county: $county,
            sequence: $sequence,
            controlDigit: $controlDigit,
        );
    }

    /**
     * Resolves the full year for foreign residents (S = 7/8), whose CNP carries
     * no century: the most recent year ending in $yy that does not put the birth
     * date after $ref.
     */
    private static function inferResidentYear(int $yy, int $month, int $day, DateTimeImmutable $ref): int
    {
        $refYear = (int) $ref->format('Y');
        $base = $refYear - $refYear % 100;
        foreach ([$base + $yy, $base - 100 + $yy] as $year) {
            if (Dates::isRealDate($year, $month, $day) && Dates::make($year, $month, $day) <= $ref) {
                return $year;
            }
        }

        // Not a real date in either century (e.g. 31 February): the date check reports it.
        return $base - 100 + $yy;
    }

    private static function sexDigit(Sex $sex, int $year, bool $resident): int
    {
        $offset = $sex === Sex::Male ? 1 : 2;

        return match (true) {
            $resident => 6 + $offset,
            $year >= 1800 && $year <= 1899 => 2 + $offset,
            $year >= 1900 && $year <= 1999 => $offset,
            $year >= 2000 && $year <= 2099 => 4 + $offset,
            default => throw new InvalidArgumentException("A CNP can only encode birth years 1800-2099, got {$year}"),
        };
    }

    /** A random birth date whose age at $ref is within [$minAge, $maxAge]. */
    private static function randomBirthDate(DateTimeImmutable $ref, int $minAge, int $maxAge, Randomizer $random): DateTimeImmutable
    {
        $latest = Dates::minusYears($ref, $minAge);
        $earliest = max(Dates::minusYears($ref, $maxAge + 1)->modify('+1 day'), Dates::parse(self::MIN_BIRTH));
        if ($earliest > $latest) {
            throw new InvalidArgumentException('No birth date in 1800-01-01 or later fits the requested age range');
        }
        $days = (int) $earliest->diff($latest)->days;

        return $earliest->modify('+' . $random->getInt(0, $days) . ' days');
    }

    private static function checkInt(int $value, int $min, int $max, string $label): void
    {
        if ($value < $min || $value > $max) {
            throw new InvalidArgumentException("{$label} must be an integer between {$min} and {$max}, got {$value}");
        }
    }
}
