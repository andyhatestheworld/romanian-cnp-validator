<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

use DateTimeImmutable;
use DateTimeInterface;
use DateTimeZone;
use InvalidArgumentException;

/**
 * Calendar-date helpers. Every date is a DateTimeImmutable at midnight UTC,
 * so comparisons never depend on the server's time zone.
 *
 * @internal
 */
final class Dates
{
    private static ?DateTimeZone $utc = null;

    /** Builds a date from a string already known to be a valid YYYY-MM-DD. */
    public static function parse(string $ymd): DateTimeImmutable
    {
        $date = DateTimeImmutable::createFromFormat('!Y-m-d', $ymd, self::$utc ??= new DateTimeZone('UTC'));
        if ($date === false) {
            throw new InvalidArgumentException("Not a date: {$ymd}");
        }

        return $date;
    }

    public static function make(int $year, int $month, int $day): DateTimeImmutable
    {
        return self::parse(sprintf('%04d-%02d-%02d', $year, $month, $day));
    }

    /** Normalises a date-like input. null means today (in the default time zone). */
    public static function fromInput(DateTimeInterface|string|null $value, string $label): DateTimeImmutable
    {
        if ($value === null) {
            return self::parse(date('Y-m-d'));
        }
        if ($value instanceof DateTimeInterface) {
            return self::parse($value->format('Y-m-d'));
        }
        if (preg_match('/^(\d{4})-(\d{2})-(\d{2})$/D', $value, $m) === 1
            && self::isRealDate((int) $m[1], (int) $m[2], (int) $m[3])) {
            return self::parse($value);
        }

        throw new InvalidArgumentException("{$label} must be a real date in YYYY-MM-DD format, got \"{$value}\"");
    }

    public static function isRealDate(int $year, int $month, int $day): bool
    {
        return $year >= 1 && checkdate($month, $day, $year);
    }

    public static function daysInMonth(int $year, int $month): int
    {
        return (int) self::make($year, $month, 1)->format('t');
    }

    /** Full years between $birth and $ref. */
    public static function ageAt(DateTimeImmutable $birth, DateTimeImmutable $ref): int
    {
        $hadBirthday = $ref->format('md') >= $birth->format('md');

        return (int) $ref->format('Y') - (int) $birth->format('Y') - ($hadBirthday ? 0 : 1);
    }

    /** The same calendar day $years earlier; 29 February falls back to 28 February. */
    public static function minusYears(DateTimeImmutable $date, int $years): DateTimeImmutable
    {
        $year = (int) $date->format('Y') - $years;
        $month = (int) $date->format('n');
        $day = min((int) $date->format('j'), self::daysInMonth($year, $month));

        return self::make($year, $month, $day);
    }
}
