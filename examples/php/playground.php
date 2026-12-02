<?php

/**
 * Terminal playground for the PHP package.
 *
 * Uses the local source in packages/php/src, so nothing needs to be installed
 * (PHP 8.3+, no Composer required). Run it without arguments for a menu:
 *
 *     php examples/php/playground.php
 *
 * or call a command directly:
 *
 *     php examples/php/playground.php validate 1900101120013
 *     php examples/php/playground.php generate --sex=female --min-age=18 --max-age=30 --count=5
 *     php examples/php/playground.php test vectors
 *     php examples/php/playground.php test mine            # runs my_tests.txt
 *     php examples/php/playground.php test stress --count=20000
 *
 * The test commands exit with code 1 when a test fails.
 */

declare(strict_types=1);

use Random\Engine\Mt19937;
use Random\Randomizer;
use RomanianCnpValidator\Cnp;
use RomanianCnpValidator\CnpInfo;

const ROOT = __DIR__ . '/../..';
const VECTORS_FILE = ROOT . '/spec/test-vectors.json';
const MY_TESTS_FILE = __DIR__ . '/my_tests.txt';

spl_autoload_register(static function (string $class): void {
    $prefix = 'RomanianCnpValidator\\';
    if (str_starts_with($class, $prefix)) {
        $file = ROOT . '/packages/php/src/' . str_replace('\\', '/', substr($class, strlen($prefix))) . '.php';
        if (is_file($file)) {
            require $file;
        }
    }
});

// ---- helpers ----------------------------------------------------------------------

function printInfo(CnpInfo $info): void
{
    $c = $info->county;
    $rows = [
        'sex' => $info->sex->value,
        'birth date' => $info->birthDate->format('Y-m-d'),
        'age' => (string) $info->age,
        'century inferred' => $info->centuryInferred ? 'true' : 'false',
        'resident' => $info->resident ? 'true' : 'false',
        'county' => sprintf('%s - %s (%s, %s)', $c->code, $c->name, $c->iso3166_2 ?? 'no ISO code', $c->type->value),
        'sequence' => sprintf('%03d', $info->sequence),
        'control digit' => (string) $info->controlDigit,
    ];
    foreach ($rows as $label => $value) {
        printf("  %-17s %s\n", $label, $value);
    }
}

function checkCnp(string $cnp, ?string $referenceDate): void
{
    $result = Cnp::validate($cnp, $referenceDate);
    if ($result->valid) {
        echo "{$cnp}: VALID\n";
        $info = Cnp::parse($cnp, $referenceDate);
        if ($info !== null) {
            printInfo($info);
        }
    } else {
        echo "{$cnp}: INVALID ({$result->error?->value}) {$result->message}\n";
    }
}

/**
 * @param array<string, string> $expected
 * @return list<string>
 */
function compareFields(CnpInfo $info, array $expected): array
{
    $actual = [
        'sex' => $info->sex->value,
        'birthDate' => $info->birthDate->format('Y-m-d'),
        'age' => (string) $info->age,
        'county' => $info->county->code,
        'countyCode' => $info->county->code,
        'resident' => $info->resident ? 'true' : 'false',
        'centuryInferred' => $info->centuryInferred ? 'true' : 'false',
        'sequence' => (string) $info->sequence,
    ];
    $aliases = ['birth_date' => 'birthDate', 'century_inferred' => 'centuryInferred', 'county_code' => 'countyCode'];
    $problems = [];
    foreach ($expected as $key => $value) {
        $key = $aliases[$key] ?? $key;
        $got = $actual[$key] ?? null;
        if ($got === null) {
            $problems[] = "{$key}: unknown field";
        } elseif ($got !== strtolower($value) && $got !== $value) {
            $problems[] = "{$key}: expected {$value}, got {$got}";
        }
    }

    return $problems;
}

/**
 * @param array<string, string> $fields
 * @return array{bool, string}
 */
function runCase(string $cnp, string $expected, array $fields, string $referenceDate): array
{
    try {
        $result = Cnp::validate($cnp, $referenceDate);
    } catch (InvalidArgumentException $e) {
        return [false, $e->getMessage()];
    }
    if ($expected === 'valid') {
        if (!$result->valid) {
            return [false, "expected valid, got {$result->error?->value}"];
        }
        $info = Cnp::parse($cnp, $referenceDate);
        $problems = $info === null ? ['could not parse'] : compareFields($info, $fields);

        return [$problems === [], implode('; ', $problems)];
    }
    if ($result->valid) {
        return [false, "expected {$expected}, but the CNP is valid"];
    }
    if ($result->error?->value !== $expected) {
        return [false, "expected {$expected}, got {$result->error?->value}"];
    }

    return [true, ''];
}

/** @param list<array{name: string, input: string, passed: bool, details: string}> $outcomes */
function printReport(array $outcomes, bool $verbose): int
{
    $shown = array_filter($outcomes, static fn (array $o): bool => $verbose || !$o['passed']);
    foreach ($shown as $o) {
        printf("%s  %-15s %s\n", $o['passed'] ? 'PASS' : 'FAIL', $o['input'], $o['name']);
        if ($o['details'] !== '') {
            echo "      {$o['details']}\n";
        }
    }
    if ($shown !== []) {
        echo "\n";
    }
    $failed = count(array_filter($outcomes, static fn (array $o): bool => !$o['passed']));
    $total = count($outcomes);
    if ($failed > 0) {
        echo "FAIL: {$failed} of {$total} tests failed.\n";

        return 1;
    }
    echo "PASS: all {$total} tests passed.\n";

    return 0;
}

// ---- tests --------------------------------------------------------------------------

function testVectors(bool $verbose): int
{
    /** @var array{referenceDate: string, valid: list<array{cnp: string, description: string, expected: array<string, scalar>}>, invalid: list<array{cnp: string, description: string, error: string}>} $v */
    $v = json_decode((string) file_get_contents(VECTORS_FILE), true, flags: JSON_THROW_ON_ERROR);
    $ref = $v['referenceDate'];
    $outcomes = [];
    foreach ($v['valid'] as $case) {
        $fields = array_map(static fn ($x): string => is_bool($x) ? ($x ? 'true' : 'false') : (string) $x, $case['expected']);
        [$ok, $details] = runCase($case['cnp'], 'valid', $fields, $ref);
        $outcomes[] = ['name' => $case['description'], 'input' => $case['cnp'], 'passed' => $ok, 'details' => $details];
    }
    foreach ($v['invalid'] as $case) {
        [$ok, $details] = runCase($case['cnp'], $case['error'], [], $ref);
        $outcomes[] = ['name' => "{$case['description']} ({$case['error']})", 'input' => var_export($case['cnp'], true), 'passed' => $ok, 'details' => $details];
    }
    echo "Shared test vectors (reference date {$ref})\n\n";

    return printReport($outcomes, $verbose);
}

function testMine(string $path, ?string $referenceDate, bool $verbose): int
{
    if (!is_file($path)) {
        echo "{$path} not found.\n";

        return 1;
    }
    $ref = $referenceDate ?? date('Y-m-d');
    $outcomes = [];
    foreach (file($path, FILE_IGNORE_NEW_LINES) ?: [] as $index => $raw) {
        $line = trim($raw);
        if ($line === '' || str_starts_with($line, '#')) {
            continue;
        }
        $parts = preg_split('/\s+/', $line) ?: [];
        $cnp = (string) array_shift($parts);
        $expected = $parts[0] ?? 'valid';
        $fields = [];
        $unreadable = [];
        foreach (array_slice($parts, 1) as $token) {
            $eq = strpos($token, '=');
            if ($eq !== false && $eq > 0) {
                $fields[substr($token, 0, $eq)] = substr($token, $eq + 1);
            } else {
                $unreadable[] = $token;
            }
        }
        $name = sprintf('line %d: %s', $index + 1, $parts === [] ? 'valid' : implode(' ', $parts));
        if ($unreadable !== []) {
            $outcomes[] = ['name' => $name, 'input' => $cnp, 'passed' => false, 'details' => 'cannot read "' . implode(' ', $unreadable) . '", use key=value'];
            continue;
        }
        [$ok, $details] = runCase($cnp, $expected, $fields, $ref);
        $outcomes[] = ['name' => $name, 'input' => $cnp, 'passed' => $ok, 'details' => $details];
    }
    if ($outcomes === []) {
        echo "No tests to run.\n";

        return 0;
    }
    echo 'Your tests from ' . basename($path) . " (reference date {$ref})\n\n";

    return printReport($outcomes, $verbose);
}

function testStress(int $count, ?int $seed): int
{
    $random = new Randomizer($seed === null ? null : new Mt19937($seed));
    $ref = date('Y-m-d');
    $codes = array_values(array_filter(
        array_map(static fn ($c) => $c->code, Cnp::counties()),
        static fn (string $code): bool => $code !== '47' && $code !== '48',
    ));
    $failures = [];
    $started = hrtime(true);
    for ($i = 0; $i < $count && count($failures) < 20; $i++) {
        $sex = $random->getInt(0, 1) === 0 ? 'male' : 'female';
        $resident = $random->getInt(0, 3) === 0;
        $county = $codes[$random->getInt(0, count($codes) - 1)];
        $options = sprintf('sex=%s resident=%s county=%s age=18-80', $sex, $resident ? 'true' : 'false', $county);
        try {
            $cnp = Cnp::generate(sex: $sex, minAge: 18, maxAge: 80, county: $county, resident: $resident, referenceDate: $ref, random: $random);
        } catch (InvalidArgumentException $e) {
            $failures[] = ['name' => $options, 'input' => '(none)', 'passed' => false, 'details' => $e->getMessage()];
            continue;
        }
        $info = Cnp::parse($cnp, $ref);
        if ($info === null) {
            $problems = [(string) Cnp::validate($cnp, $ref)->error?->value];
        } else {
            $problems = compareFields($info, ['sex' => $sex, 'resident' => $resident ? 'true' : 'false', 'county' => $county]);
            if ($info->age < 18 || $info->age > 80) {
                $problems[] = "age {$info->age} outside 18-80";
            }
        }
        if ($problems !== []) {
            $failures[] = ['name' => $options, 'input' => $cnp, 'passed' => false, 'details' => implode('; ', $problems)];
        }
    }
    $elapsed = intdiv(hrtime(true) - $started, 1_000_000);
    if ($failures === []) {
        echo "PASS: {$count} generated CNPs, all valid and matching their options ({$elapsed} ms).\n";

        return 0;
    }
    printReport($failures, false);

    return 1;
}

// ---- interactive menu -------------------------------------------------------------------

function ask(string $prompt, string $default = ''): string
{
    $suffix = $default !== '' ? " [{$default}]" : '';
    echo "{$prompt}{$suffix}: ";
    $line = fgets(STDIN);
    if ($line === false) {
        throw new RuntimeException('end of input');
    }
    $answer = trim($line);

    return $answer !== '' ? $answer : $default;
}

function menuGenerate(): void
{
    $sex = ask('Sex (male/female, empty = any)');
    $minAge = (int) ask('Minimum age', '0');
    $maxAge = (int) ask('Maximum age', '100');
    $county = ask('County code (empty = any)');
    $resident = str_starts_with(strtolower(ask('Foreign resident? (y/n)', 'n')), 'y');
    $count = (int) ask('How many', '5');
    for ($i = 0; $i < $count; $i++) {
        echo Cnp::generate(
            sex: $sex !== '' ? $sex : null,
            minAge: $minAge,
            maxAge: $maxAge,
            county: $county !== '' ? $county : null,
            resident: $resident,
        ), "\n";
    }
}

function menu(): int
{
    $actions = [
        '1' => ['Validate & parse a CNP', static function (): void { checkCnp(ask('CNP'), null); }],
        '2' => ['Generate CNPs', static function (): void { menuGenerate(); }],
        '3' => ['Run the shared test vectors', static function (): void { testVectors(true); }],
        '4' => ['Run your own tests (my_tests.txt)', static function (): void { testMine(MY_TESTS_FILE, null, true); }],
        '5' => ['Run the generator stress test', static function (): void { testStress((int) ask('How many', '10000'), null); }],
    ];
    echo "Romanian CNP Validator: PHP playground\n";
    while (true) {
        echo "\n";
        foreach ($actions as $key => [$label]) {
            echo "  {$key}. {$label}\n";
        }
        echo "  q. Quit\n";
        echo "\n";
        $choice = strtolower(ask('Choose'));
        if (in_array($choice, ['q', 'quit', 'exit'], true)) {
            return 0;
        }
        if (!isset($actions[$choice])) {
            echo "Unknown choice.\n";
            continue;
        }
        echo "\n";
        try {
            $actions[$choice][1]();
        } catch (InvalidArgumentException $e) {
            echo "Error: {$e->getMessage()}\n";
        }
    }
}

// ---- entry point --------------------------------------------------------------------------

/**
 * Splits argv into positional arguments and --key=value / --flag options.
 *
 * @param list<string> $argv
 * @return array{list<string>, array<string, string>}
 */
function parseArgs(array $argv): array
{
    $positional = [];
    $options = [];
    foreach ($argv as $arg) {
        if (str_starts_with($arg, '--')) {
            [$key, $value] = array_pad(explode('=', substr($arg, 2), 2), 2, 'true');
            $options[$key] = $value;
        } elseif ($arg === '-v') {
            $options['verbose'] = 'true';
        } else {
            $positional[] = $arg;
        }
    }

    return [$positional, $options];
}

/** @param list<string> $argv */
function main(array $argv): int
{
    [$args, $opt] = parseArgs($argv);
    $command = $args[0] ?? null;
    $verbose = isset($opt['verbose']);
    $date = $opt['date'] ?? null;

    try {
        if ($command === null) {
            return menu();
        }
        if ($command === 'validate') {
            foreach (array_slice($args, 1) as $cnp) {
                checkCnp($cnp, $date);
            }

            return 0;
        }
        if ($command === 'generate') {
            $random = isset($opt['seed']) ? new Randomizer(new Mt19937((int) $opt['seed'])) : null;
            for ($i = 0; $i < (int) ($opt['count'] ?? 1); $i++) {
                echo Cnp::generate(
                    sex: $opt['sex'] ?? null,
                    birthDate: $opt['birth-date'] ?? null,
                    minAge: (int) ($opt['min-age'] ?? 0),
                    maxAge: (int) ($opt['max-age'] ?? 100),
                    county: $opt['county'] ?? null,
                    resident: isset($opt['resident']),
                    referenceDate: $date,
                    random: $random,
                ), "\n";
            }

            return 0;
        }
        if ($command === 'test') {
            return match ($args[1] ?? '') {
                'vectors' => testVectors($verbose),
                'mine' => testMine($args[2] ?? MY_TESTS_FILE, $date, $verbose),
                'stress' => testStress((int) ($opt['count'] ?? 10000), isset($opt['seed']) ? (int) $opt['seed'] : null),
                default => usage(),
            };
        }

        return usage();
    } catch (InvalidArgumentException $e) {
        echo "Error: {$e->getMessage()}\n";

        return 1;
    } catch (RuntimeException) {
        echo "\n";

        return 130;
    }
}

function usage(): int
{
    echo <<<TXT
        Usage:
          php examples/php/playground.php                      interactive menu
          php examples/php/playground.php validate CNP [CNP ...] [--date=YYYY-MM-DD]
          php examples/php/playground.php generate [--sex=male|female] [--birth-date=YYYY-MM-DD]
                [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]
          php examples/php/playground.php test vectors [-v]
          php examples/php/playground.php test mine [FILE] [--date=YYYY-MM-DD] [-v]
          php examples/php/playground.php test stress [--count=N] [--seed=N]

        TXT;

    return 2;
}

exit(main(array_slice($argv, 1)));
