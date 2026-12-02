<?php

// AUTO-GENERATED from spec/counties.json by scripts/generate.py. Do not edit by hand.

declare(strict_types=1);

namespace RomanianCnpValidator;

/** @internal */
final class CountyTable
{
    /** @var list<County>|null */
    private static ?array $counties = null;

    /** @return list<County> */
    public static function all(): array
    {
        return self::$counties ??= [
            new County('01', 'Alba', 'RO-AB', CountyType::County, null),
            new County('02', 'Arad', 'RO-AR', CountyType::County, null),
            new County('03', 'Argeș', 'RO-AG', CountyType::County, null),
            new County('04', 'Bacău', 'RO-BC', CountyType::County, null),
            new County('05', 'Bihor', 'RO-BH', CountyType::County, null),
            new County('06', 'Bistrița-Năsăud', 'RO-BN', CountyType::County, null),
            new County('07', 'Botoșani', 'RO-BT', CountyType::County, null),
            new County('08', 'Brașov', 'RO-BV', CountyType::County, null),
            new County('09', 'Brăila', 'RO-BR', CountyType::County, null),
            new County('10', 'Buzău', 'RO-BZ', CountyType::County, null),
            new County('11', 'Caraș-Severin', 'RO-CS', CountyType::County, null),
            new County('12', 'Cluj', 'RO-CJ', CountyType::County, null),
            new County('13', 'Constanța', 'RO-CT', CountyType::County, null),
            new County('14', 'Covasna', 'RO-CV', CountyType::County, null),
            new County('15', 'Dâmbovița', 'RO-DB', CountyType::County, null),
            new County('16', 'Dolj', 'RO-DJ', CountyType::County, null),
            new County('17', 'Galați', 'RO-GL', CountyType::County, null),
            new County('18', 'Gorj', 'RO-GJ', CountyType::County, null),
            new County('19', 'Harghita', 'RO-HR', CountyType::County, null),
            new County('20', 'Hunedoara', 'RO-HD', CountyType::County, null),
            new County('21', 'Ialomița', 'RO-IL', CountyType::County, null),
            new County('22', 'Iași', 'RO-IS', CountyType::County, null),
            new County('23', 'Ilfov', 'RO-IF', CountyType::County, null),
            new County('24', 'Maramureș', 'RO-MM', CountyType::County, null),
            new County('25', 'Mehedinți', 'RO-MH', CountyType::County, null),
            new County('26', 'Mureș', 'RO-MS', CountyType::County, null),
            new County('27', 'Neamț', 'RO-NT', CountyType::County, null),
            new County('28', 'Olt', 'RO-OT', CountyType::County, null),
            new County('29', 'Prahova', 'RO-PH', CountyType::County, null),
            new County('30', 'Satu Mare', 'RO-SM', CountyType::County, null),
            new County('31', 'Sălaj', 'RO-SJ', CountyType::County, null),
            new County('32', 'Sibiu', 'RO-SB', CountyType::County, null),
            new County('33', 'Suceava', 'RO-SV', CountyType::County, null),
            new County('34', 'Teleorman', 'RO-TR', CountyType::County, null),
            new County('35', 'Timiș', 'RO-TM', CountyType::County, null),
            new County('36', 'Tulcea', 'RO-TL', CountyType::County, null),
            new County('37', 'Vaslui', 'RO-VS', CountyType::County, null),
            new County('38', 'Vâlcea', 'RO-VL', CountyType::County, null),
            new County('39', 'Vrancea', 'RO-VN', CountyType::County, null),
            new County('40', 'București', 'RO-B', CountyType::Municipality, null),
            new County('41', 'București, Sectorul 1', 'RO-B', CountyType::Sector, null),
            new County('42', 'București, Sectorul 2', 'RO-B', CountyType::Sector, null),
            new County('43', 'București, Sectorul 3', 'RO-B', CountyType::Sector, null),
            new County('44', 'București, Sectorul 4', 'RO-B', CountyType::Sector, null),
            new County('45', 'București, Sectorul 5', 'RO-B', CountyType::Sector, null),
            new County('46', 'București, Sectorul 6', 'RO-B', CountyType::Sector, null),
            new County('47', 'București, Sectorul 7', 'RO-B', CountyType::Sector, Dates::parse('1979-08-03')),
            new County('48', 'București, Sectorul 8', 'RO-B', CountyType::Sector, Dates::parse('1979-08-03')),
            new County('51', 'Călărași', 'RO-CL', CountyType::County, null),
            new County('52', 'Giurgiu', 'RO-GR', CountyType::County, null),
            new County('70', 'Cod unic național (SIIEASC)', null, CountyType::National, null),
        ];
    }
}
