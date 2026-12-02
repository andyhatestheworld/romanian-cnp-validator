<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

/** Sex encoded in the first digit (S). */
enum Sex: string
{
    case Male = 'male';
    case Female = 'female';
}
