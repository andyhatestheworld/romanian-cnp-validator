<?php

declare(strict_types=1);

namespace RomanianCnpValidator;

/** What a JJ code refers to. */
enum CountyType: string
{
    case County = 'county';
    case Municipality = 'municipality';
    case Sector = 'sector';
    case National = 'national';
}
