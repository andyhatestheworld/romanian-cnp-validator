<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

/** Outcome of Cnp::validate(). */
final readonly class ValidationResult
{
    public function __construct(
        public bool $valid,
        public ?CnpError $error = null,
        public ?string $message = null,
    ) {
    }
}
