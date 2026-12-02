<?php
// Cross-check runner for the PHP package. Loads packages/php/src directly (no Composer needed). See run.sh.
declare(strict_types=1);

use Random\Engine\Mt19937;
use Random\Randomizer;
use RomanianCnpValidator\Cnp;

spl_autoload_register(static function (string $class): void {
    $prefix = 'RomanianCnpValidator\\';
    if (str_starts_with($class, $prefix)) {
        require __DIR__ . '/../../packages/php/src/' . str_replace('\\', '/', substr($class, strlen($prefix))) . '.php';
    }
});

[, $mode, $arg, $ref] = $argv;
$out = fopen('php://stdout', 'w');
if ($mode === 'validate') {
    $data = explode("\n", (string) file_get_contents($arg));
    array_pop($data);
    foreach ($data as $c) {
        $r = Cnp::validate($c, $ref);
        if (!$r->valid) {
            fwrite($out, "{$c}|{$r->error->value}\n");
            continue;
        }
        $i = Cnp::parse($c, $ref);
        fwrite($out, sprintf("%s|OK|%s|%s|%d|%d|%d|%s|%d|%d\n", $c, $i->sex->value, $i->birthDate->format('Y-m-d'),
            $i->age, (int) $i->centuryInferred, (int) $i->resident, $i->county->code, $i->sequence, $i->controlDigit));
    }
} else {
    $random = new Randomizer(new Mt19937(3));
    $codes = array_map(static fn ($c) => $c->code, Cnp::counties());
    for ($k = 0; $k < (int) $arg; $k++) {
        try {
            fwrite($out, Cnp::generate(
                sex: $k % 2 ? 'female' : 'male',
                minAge: $k % 40,
                maxAge: $k % 40 + 5 + $k % 90,
                county: $k % 5 === 0 ? $codes[$k % count($codes)] : null,
                resident: $k % 3 === 0,
                referenceDate: $ref,
                random: $random,
            ) . "\n");
        } catch (InvalidArgumentException) {
        }
    }
}
