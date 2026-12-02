<?php

declare(strict_types=1);

namespace RomanianCnpValidator\Tests;

use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use RomanianCnpValidator\Cnp;
use RomanianCnpValidator\CnpError;

/** Runs the shared test vectors from spec/test-vectors.json. */
final class VectorsTest extends TestCase
{
    /** @var array{referenceDate: string, valid: list<array{cnp: string, description: string, expected: array<string, mixed>}>, invalid: list<array{cnp: string, description: string, error: string}>}|null */
    private static ?array $vectors = null;

    /** @return array{referenceDate: string, valid: list<array{cnp: string, description: string, expected: array<string, mixed>}>, invalid: list<array{cnp: string, description: string, error: string}>} */
    private static function vectors(): array
    {
        if (self::$vectors === null) {
            $json = file_get_contents(__DIR__ . '/../../../spec/test-vectors.json');
            self::assertIsString($json);
            /** @var array{referenceDate: string, valid: list<array{cnp: string, description: string, expected: array<string, mixed>}>, invalid: list<array{cnp: string, description: string, error: string}>} $data */
            $data = json_decode($json, true, flags: JSON_THROW_ON_ERROR);
            self::$vectors = $data;
        }

        return self::$vectors;
    }

    /** @return iterable<string, array{string, array<string, mixed>}> */
    public static function validCases(): iterable
    {
        foreach (self::vectors()['valid'] as $case) {
            yield "{$case['cnp']} {$case['description']}" => [$case['cnp'], $case['expected']];
        }
    }

    /** @return iterable<string, array{string, string}> */
    public static function invalidCases(): iterable
    {
        foreach (self::vectors()['invalid'] as $case) {
            yield var_export($case['cnp'], true) . " {$case['description']}" => [$case['cnp'], $case['error']];
        }
    }

    /** @param array<string, mixed> $expected */
    #[DataProvider('validCases')]
    public function testValid(string $cnp, array $expected): void
    {
        $ref = self::vectors()['referenceDate'];
        self::assertTrue(Cnp::validate($cnp, $ref)->valid);
        self::assertTrue(Cnp::isValid($cnp, $ref));
        $info = Cnp::parse($cnp, $ref);
        self::assertNotNull($info);
        self::assertSame($expected, [
            'sex' => $info->sex->value,
            'birthDate' => $info->birthDate->format('Y-m-d'),
            'centuryInferred' => $info->centuryInferred,
            'resident' => $info->resident,
            'countyCode' => $info->county->code,
            'sequence' => $info->sequence,
        ]);
    }

    #[DataProvider('invalidCases')]
    public function testInvalid(string $cnp, string $error): void
    {
        $ref = self::vectors()['referenceDate'];
        $result = Cnp::validate($cnp, $ref);
        self::assertFalse($result->valid);
        self::assertSame(CnpError::from($error), $result->error);
        self::assertFalse(Cnp::isValid($cnp, $ref));
        self::assertNull(Cnp::parse($cnp, $ref));
    }
}
