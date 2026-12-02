<?php

// Mirrors packages/python/tests/test_api.py and packages/javascript/test/api.test.ts one-to-one:
// keep the three files in sync.

declare(strict_types=1);

namespace RomanianCnpValidator\Tests;

use DateTimeImmutable;
use Error;
use InvalidArgumentException;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use Random\Engine\Mt19937;
use Random\Randomizer;
use RomanianCnpValidator\Cnp;
use RomanianCnpValidator\CnpError;
use RomanianCnpValidator\CountyType;
use RomanianCnpValidator\Sex;
use TypeError;

final class ApiTest extends TestCase
{
    private const REF = '2026-12-01';

    private static function seeded(int $seed): Randomizer
    {
        return new Randomizer(new Mt19937($seed));
    }

    // ---- computeControlDigit -----------------------------------------------------

    public function testControlDigitAppliesTheWeights(): void
    {
        // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
        self::assertSame('279146358279', Cnp::CONTROL_KEY);
        self::assertSame(3, Cnp::computeControlDigit('190010112001'));
    }

    public function testControlDigitRemainder10Becomes1(): void
    {
        self::assertSame(1, Cnp::computeControlDigit('190010112003'));
    }

    /** @return iterable<string, array{mixed}> */
    public static function notTwelveDigits(): iterable
    {
        yield '11 digits' => ['19001011200'];
        yield '13 digits' => ['1900101120011'];
        yield 'a letter' => ['19001011200A'];
        yield 'an integer' => [190010112001];
    }

    #[DataProvider('notTwelveDigits')]
    public function testControlDigitRejectsAnythingBut12Digits(mixed $bad): void
    {
        $this->expectException(TypeError::class);
        Cnp::computeControlDigit($bad);
    }

    // ---- validate / isValid ----------------------------------------------------------

    /** @return iterable<string, array{mixed}> */
    public static function nonStrings(): iterable
    {
        yield 'an integer' => [1900101120013];
        yield 'null' => [null];
        yield 'an array' => [['1900101120013']];
    }

    #[DataProvider('nonStrings')]
    public function testRejectsNonStrings(mixed $bad): void
    {
        self::assertSame(CnpError::NotAString, Cnp::validate($bad)->error);
    }

    public function testResultHasValidFlagErrorAndMessage(): void
    {
        self::assertTrue(Cnp::validate('1900101120013', self::REF)->valid);
        $result = Cnp::validate('1900101120014', self::REF);
        self::assertFalse($result->valid);
        self::assertStringContainsString('control digit', (string) $result->message);
        self::assertSame('INVALID_CONTROL_DIGIT', $result->error?->value);
    }

    public function testReferenceDateAcceptsDateTimeAndString(): void
    {
        foreach ([new DateTimeImmutable('2026-12-01'), new DateTimeImmutable('2026-12-01 23:59'), self::REF] as $ref) {
            self::assertTrue(Cnp::isValid('5000229400502', $ref));
        }
    }

    /** @return iterable<string, array{string}> */
    public static function malformedDates(): iterable
    {
        foreach (['2026-02-30', '2026-1-1', '20261201', 'not a date'] as $bad) {
            yield $bad => [$bad];
        }
    }

    #[DataProvider('malformedDates')]
    public function testRejectsMalformedReferenceDate(string $bad): void
    {
        $this->expectException(InvalidArgumentException::class);
        Cnp::validate('5000229400502', $bad);
    }

    public function testDefaultReferenceDateIsToday(): void
    {
        self::assertTrue(Cnp::isValid(Cnp::generate()));
    }

    // ---- parse ---------------------------------------------------------------------

    public function testParseReturnsEveryComponent(): void
    {
        $info = Cnp::parse('2851231431232', self::REF);
        self::assertNotNull($info);
        self::assertSame('2851231431232', $info->cnp);
        self::assertSame(Sex::Female, $info->sex);
        self::assertSame('1985-12-31', $info->birthDate->format('Y-m-d'));
        self::assertSame(40, $info->age);
        self::assertFalse($info->centuryInferred);
        self::assertFalse($info->resident);
        self::assertSame(Cnp::getCounty('43'), $info->county);
        self::assertSame('București, Sectorul 3', $info->county->name);
        self::assertSame(123, $info->sequence);
        self::assertSame(2, $info->controlDigit);
    }

    public function testAgeAroundTheBirthday(): void
    {
        self::assertSame(36, Cnp::parse('1900101120013', '2026-12-31')?->age);
        self::assertSame(37, Cnp::parse('1900101120013', '2027-01-01')?->age);
    }

    public function testNationalCode70(): void
    {
        $county = Cnp::parse('6240615700018', self::REF)?->county;
        self::assertNotNull($county);
        self::assertSame(['70', CountyType::National, null], [$county->code, $county->type, $county->iso3166_2]);
    }

    public function testParseResultIsImmutable(): void
    {
        $info = Cnp::parse('1900101120013', self::REF);
        self::assertNotNull($info);
        $this->expectException(Error::class);
        // @phpstan-ignore property.readOnlyAssignOutOfClass
        $info->sex = Sex::Female;
    }

    // ---- counties --------------------------------------------------------------------

    public function testCountyTable(): void
    {
        $counties = Cnp::counties();
        self::assertCount(51, $counties);
        self::assertCount(41, array_filter($counties, static fn ($c) => $c->type === CountyType::County));
        self::assertSame('1979-08-03', Cnp::getCounty('47')?->validUntil?->format('Y-m-d'));
        self::assertNull(Cnp::getCounty('99'));
    }

    public function testCountyTableCannotBeModified(): void
    {
        $county = Cnp::counties()[0];
        $this->expectException(Error::class);
        // @phpstan-ignore property.readOnlyAssignOutOfClass
        $county->name = 'x';
    }

    // ---- generate -----------------------------------------------------------------------

    public function testGenerateProperty(): void
    {
        $random = self::seeded(42);
        for ($i = 0; $i < 5000; $i++) {
            $resident = $i % 4 === 0;
            $sex = $i % 2 === 0 ? Sex::Male : Sex::Female;
            $cnp = Cnp::generate(sex: $sex, maxAge: $resident ? 99 : 120, resident: $resident, referenceDate: self::REF, random: $random);
            $info = Cnp::parse($cnp, self::REF);
            self::assertNotNull($info, $cnp);
            self::assertSame($sex, $info->sex);
            self::assertSame($resident, $info->resident);
            self::assertNotSame('70', $info->county->code);
        }
    }

    public function testGenerateIsReproducibleWithASeed(): void
    {
        $run = static function (): array {
            $random = self::seeded(7);

            return array_map(static fn () => Cnp::generate(referenceDate: self::REF, random: $random), [1, 2, 3]);
        };
        self::assertSame($run(), $run());
    }

    public function testGenerateExactOptions(): void
    {
        $cnp = Cnp::generate(sex: 'female', birthDate: '2000-02-29', county: '12', sequence: 7, referenceDate: self::REF);
        self::assertSame('600022912007', substr($cnp, 0, 12));
        self::assertSame('2000-02-29', Cnp::parse($cnp, self::REF)?->birthDate->format('Y-m-d'));
    }

    public function testGenerateAgeRange(): void
    {
        $random = self::seeded(7);
        for ($i = 0; $i < 1000; $i++) {
            $info = Cnp::parse(Cnp::generate(minAge: 18, maxAge: 25, referenceDate: self::REF, random: $random), self::REF);
            self::assertNotNull($info);
            self::assertGreaterThanOrEqual(18, $info->age);
            self::assertLessThanOrEqual(25, $info->age);
        }
    }

    /** @return iterable<string, array{array<string, mixed>, string}> */
    public static function centuryCases(): iterable
    {
        yield 'male 1850' => [['sex' => 'male', 'birthDate' => '1850-06-01'], '3'];
        yield 'female 1950' => [['sex' => 'female', 'birthDate' => '1950-06-01'], '2'];
        yield 'male 2010' => [['sex' => 'male', 'birthDate' => '2010-06-01'], '5'];
        yield 'female resident 2010' => [['sex' => 'female', 'birthDate' => new DateTimeImmutable('2010-06-01'), 'resident' => true], '8'];
    }

    /** @param array<string, mixed> $options */
    #[DataProvider('centuryCases')]
    public function testGenerateCenturyDigit(array $options, string $firstDigit): void
    {
        // @phpstan-ignore argument.type
        self::assertSame($firstDigit, Cnp::generate(...$options, referenceDate: self::REF)[0]);
    }

    public function testGenerateDefunctSectors(): void
    {
        self::assertTrue(Cnp::isValid(Cnp::generate(birthDate: '1979-08-03', county: '48', referenceDate: self::REF), self::REF));
        // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
        $random = self::seeded(3);
        for ($i = 0; $i < 200; $i++) {
            self::assertTrue(Cnp::isValid(Cnp::generate(county: '47', referenceDate: self::REF, random: $random), self::REF));
        }
        try {
            Cnp::generate(maxAge: 30, county: '47', referenceDate: self::REF);
            self::fail('Expected InvalidArgumentException');
        } catch (InvalidArgumentException $e) {
            self::assertStringContainsString('Could not generate', $e->getMessage());
        }
        $this->expectExceptionMessageMatches('/1979-08-03/');
        Cnp::generate(birthDate: '1979-08-04', county: '47', referenceDate: self::REF);
    }

    public function testGenerateRefusesResidentDatesThatCannotRoundTrip(): void
    {
        // The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
        foreach ([null, '47'] as $county) {
            try {
                Cnp::generate(birthDate: '1920-01-01', county: $county, resident: true, referenceDate: self::REF);
                self::fail('Expected InvalidArgumentException');
            } catch (InvalidArgumentException $e) {
                self::assertStringContainsString('2020-01-01', $e->getMessage());
            }
        }
    }

    /** @return iterable<string, array{array<string, mixed>}> */
    public static function badOptions(): iterable
    {
        yield 'unknown county' => [['county' => '99']];
        yield 'sequence 0' => [['sequence' => 0]];
        yield 'sequence 1000' => [['sequence' => 1000]];
        yield 'min age above max age' => [['minAge' => 30, 'maxAge' => 20]];
        yield 'birth date after reference date' => [['birthDate' => '2030-01-01', 'referenceDate' => self::REF]];
        yield 'birth year before 1800' => [['birthDate' => '1799-12-31', 'referenceDate' => '1850-01-01']];
        yield 'unknown sex' => [['sex' => 'other']];
    }

    /** @param array<string, mixed> $options */
    #[DataProvider('badOptions')]
    public function testGenerateRejectsBadOptions(array $options): void
    {
        $this->expectException(InvalidArgumentException::class);
        // @phpstan-ignore argument.type
        Cnp::generate(...$options);
    }
}
