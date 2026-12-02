<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

use DateTimeImmutable;

/** One entry of the JJ (county) table. */
final readonly class County
{
    public function __construct(
        /** Two-digit code, exactly as it appears in the CNP (e.g. "01", "41", "70"). */
        public string $code,
        /** Romanian name with correct diacritics. */
        public string $name,
        /** ISO 3166-2 subdivision code, or null for the national code 70. */
        public ?string $iso3166_2,
        public CountyType $type,
        /** Last birth date (inclusive, midnight UTC) for which the code can appear, or null if open-ended. */
        public ?DateTimeImmutable $validUntil,
    ) {
    }
}
