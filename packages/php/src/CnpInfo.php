<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

use DateTimeImmutable;

/** Everything a valid CNP encodes. */
final readonly class CnpInfo
{
    public function __construct(
        public string $cnp,
        public Sex $sex,
        /** Birth date at midnight UTC. Use ->format('Y-m-d') for the ISO date. */
        public DateTimeImmutable $birthDate,
        /** Full years at the reference date. */
        public int $age,
        /**
         * True for foreign residents (S = 7/8): the CNP does not encode the century,
         * so the year is the most recent one that is not in the future.
         */
        public bool $centuryInferred,
        /** True when S is 7 or 8 (foreign citizen residing in Romania). */
        public bool $resident,
        public County $county,
        /** NNN, 1 to 999. */
        public int $sequence,
        /** C, 0 to 9. */
        public int $controlDigit,
    ) {
    }
}
