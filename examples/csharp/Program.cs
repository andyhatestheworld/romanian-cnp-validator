// Terminal playground for the C# package. Uses the local source in packages/csharp.
//
//     dotnet run --project examples/csharp                                  interactive menu
//     dotnet run --project examples/csharp -- validate 1900101120013
//     dotnet run --project examples/csharp -- generate --sex=female --min-age=18 --max-age=30 --count=5 --seed=42
//     dotnet run --project examples/csharp -- test vectors
//     dotnet run --project examples/csharp -- test mine                     # runs examples/csharp/my_tests.txt
//     dotnet run --project examples/csharp -- test stress --count=20000
//
// The test commands exit with code 1 when a test fails.
using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using RomanianCnpValidator;

Console.OutputEncoding = Encoding.UTF8; // county names have diacritics

var root = FindRoot();
var myTests = Path.Combine(root, "examples", "csharp", "my_tests.txt");

var positional = new List<string>();
var opt = new Dictionary<string, string>();
foreach (var a in args)
{
    if (a.StartsWith("--", StringComparison.Ordinal))
    {
        var eq = a.IndexOf('=');
        opt[eq < 0 ? a[2..] : a[2..eq]] = eq < 0 ? "true" : a[(eq + 1)..];
    }
    else if (a == "-v") opt["verbose"] = "true";
    else positional.Add(a);
}
var verbose = opt.ContainsKey("verbose");

try
{
    DateTime? date = opt.TryGetValue("date", out var d) ? ParseDate(d) : null;
    if (positional.Count == 0) return Menu();
    switch (positional[0])
    {
        case "validate":
            foreach (var cnp in positional.Skip(1)) Check(cnp, date);
            return 0;
        case "generate":
        {
            var o = new GenerateOptions
            {
                Sex = opt.GetValueOrDefault("sex") switch { "male" => Sex.Male, "female" => Sex.Female, _ => null },
                BirthDate = opt.TryGetValue("birth-date", out var b) ? ParseDate(b) : null,
                MinAge = int.Parse(opt.GetValueOrDefault("min-age", "0"), CultureInfo.InvariantCulture),
                MaxAge = int.Parse(opt.GetValueOrDefault("max-age", "100"), CultureInfo.InvariantCulture),
                County = opt.GetValueOrDefault("county"),
                Resident = opt.ContainsKey("resident"),
                ReferenceDate = date,
                Random = opt.TryGetValue("seed", out var s) ? new Random(int.Parse(s, CultureInfo.InvariantCulture)) : null,
            };
            var count = int.Parse(opt.GetValueOrDefault("count", "1"), CultureInfo.InvariantCulture);
            for (var i = 0; i < count; i++) Console.WriteLine(Cnp.Generate(o));
            return 0;
        }
        case "test" when positional.Count >= 2:
            return positional[1] switch
            {
                "vectors" => TestVectors(verbose),
                "mine" => TestMine(positional.Count > 2 ? positional[2] : myTests, date, verbose),
                "stress" => TestStress(int.Parse(opt.GetValueOrDefault("count", "10000"), CultureInfo.InvariantCulture),
                    opt.TryGetValue("seed", out var seed) ? int.Parse(seed, CultureInfo.InvariantCulture) : null),
                _ => Usage(),
            };
        default:
            return Usage();
    }
}
catch (ArgumentException e)
{
    Console.WriteLine($"Error: {e.Message}");
    return 1;
}
catch (EndOfStreamException)
{
    Console.WriteLine();
    return 130;
}

// ---- helpers ----------------------------------------------------------------------

static string FindRoot()
{
    var dir = new DirectoryInfo(AppContext.BaseDirectory);
    while (dir != null && !File.Exists(Path.Combine(dir.FullName, "spec", "test-vectors.json"))) dir = dir.Parent;
    return dir?.FullName ?? Directory.GetCurrentDirectory();
}

static DateTime ParseDate(string text) =>
    DateTime.TryParseExact(text, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var d)
        ? d
        : throw new ArgumentException($"date must be a real date in YYYY-MM-DD format, got \"{text}\"");

static string Iso(DateTime d) => d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
static string Lower(bool b) => b ? "true" : "false";
static string SexText(Sex s) => s == Sex.Male ? "male" : "female";

static void Check(string cnp, DateTime? reference)
{
    var result = Cnp.Validate(cnp, reference);
    if (!result)
    {
        Console.WriteLine($"{cnp}: INVALID ({result.Error!.Value.ToCode()}) {result.Message}");
        return;
    }
    var i = Cnp.Parse(cnp, reference)!;
    Console.WriteLine($"{cnp}: VALID");
    foreach (var (label, value) in new[]
             {
                 ("sex", SexText(i.Sex)),
                 ("birth date", Iso(i.BirthDate)),
                 ("age", i.Age.ToString(CultureInfo.InvariantCulture)),
                 ("century inferred", Lower(i.CenturyInferred)),
                 ("resident", Lower(i.Resident)),
                 ("county", $"{i.County.Code} - {i.County.Name} ({i.County.Iso3166_2 ?? "no ISO code"}, {i.County.Type.ToString().ToLowerInvariant()})"),
                 ("sequence", i.Sequence.ToString("D3", CultureInfo.InvariantCulture)),
                 ("control digit", i.ControlDigit.ToString(CultureInfo.InvariantCulture)),
             })
    {
        Console.WriteLine($"  {label,-17} {value}");
    }
}

static List<string> CompareFields(CnpInfo info, IReadOnlyDictionary<string, string> expected)
{
    var actual = new Dictionary<string, string>
    {
        ["sex"] = SexText(info.Sex),
        ["birthDate"] = Iso(info.BirthDate),
        ["age"] = info.Age.ToString(CultureInfo.InvariantCulture),
        ["county"] = info.County.Code,
        ["countyCode"] = info.County.Code,
        ["resident"] = Lower(info.Resident),
        ["centuryInferred"] = Lower(info.CenturyInferred),
        ["sequence"] = info.Sequence.ToString(CultureInfo.InvariantCulture),
    };
    var aliases = new Dictionary<string, string>
    {
        ["birth_date"] = "birthDate", ["century_inferred"] = "centuryInferred", ["county_code"] = "countyCode",
    };
    var problems = new List<string>();
    foreach (var (rawKey, value) in expected)
    {
        var key = aliases.GetValueOrDefault(rawKey, rawKey);
        if (!actual.TryGetValue(key, out var got)) problems.Add($"{key}: unknown field");
        else if (got != value.ToLowerInvariant() && got != value) problems.Add($"{key}: expected {value}, got {got}");
    }
    return problems;
}

static (bool Ok, string Details) RunCase(string cnp, string expected, IReadOnlyDictionary<string, string> fields, DateTime reference)
{
    var result = Cnp.Validate(cnp, reference);
    if (expected == "valid")
    {
        if (!result) return (false, $"expected valid, got {result.Error!.Value.ToCode()}");
        var problems = CompareFields(Cnp.Parse(cnp, reference)!, fields);
        return (problems.Count == 0, string.Join("; ", problems));
    }
    if (result) return (false, $"expected {expected}, but the CNP is valid");
    var got = result.Error!.Value.ToCode();
    return got == expected ? (true, "") : (false, $"expected {expected}, got {got}");
}

static int Report(List<(string Name, string Input, bool Passed, string Details)> outcomes, bool verbose)
{
    var shown = outcomes.Where(o => verbose || !o.Passed).ToList();
    foreach (var o in shown)
    {
        Console.WriteLine($"{(o.Passed ? "PASS" : "FAIL")}  {o.Input,-15} {o.Name}");
        if (o.Details.Length > 0) Console.WriteLine($"      {o.Details}");
    }
    if (shown.Count > 0) Console.WriteLine();
    var failed = outcomes.Count(o => !o.Passed);
    Console.WriteLine(failed > 0 ? $"FAIL: {failed} of {outcomes.Count} tests failed." : $"PASS: all {outcomes.Count} tests passed.");
    return failed > 0 ? 1 : 0;
}

int TestVectors(bool verbose)
{
    using var doc = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "spec", "test-vectors.json")));
    var v = doc.RootElement;
    var reference = ParseDate(v.GetProperty("referenceDate").GetString()!);
    var outcomes = new List<(string, string, bool, string)>();
    foreach (var c in v.GetProperty("valid").EnumerateArray())
    {
        var fields = c.GetProperty("expected").EnumerateObject().ToDictionary(
            p => p.Name,
            p => p.Value.ValueKind switch
            {
                JsonValueKind.True => "true",
                JsonValueKind.False => "false",
                JsonValueKind.Number => p.Value.GetInt32().ToString(CultureInfo.InvariantCulture),
                _ => p.Value.GetString()!,
            });
        var (ok, details) = RunCase(c.GetProperty("cnp").GetString()!, "valid", fields, reference);
        outcomes.Add((c.GetProperty("description").GetString()!, c.GetProperty("cnp").GetString()!, ok, details));
    }
    foreach (var c in v.GetProperty("invalid").EnumerateArray())
    {
        var error = c.GetProperty("error").GetString()!;
        var (ok, details) = RunCase(c.GetProperty("cnp").GetString()!, error, new Dictionary<string, string>(), reference);
        outcomes.Add(($"{c.GetProperty("description").GetString()} ({error})", $"'{c.GetProperty("cnp").GetString()}'", ok, details));
    }
    Console.WriteLine($"Shared test vectors (reference date {Iso(reference)})\n");
    return Report(outcomes, verbose);
}

static int TestMine(string path, DateTime? referenceDate, bool verbose)
{
    if (!File.Exists(path))
    {
        Console.WriteLine($"{path} not found.");
        return 1;
    }
    var reference = referenceDate ?? DateTime.Today;
    var outcomes = new List<(string, string, bool, string)>();
    var number = 0;
    foreach (var raw in File.ReadLines(path))
    {
        number++;
        var parts = raw.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length == 0 || parts[0].StartsWith('#')) continue;
        var expected = parts.Length > 1 ? parts[1] : "valid";
        var fields = new Dictionary<string, string>();
        var unreadable = new List<string>();
        foreach (var token in parts.Skip(2))
        {
            var eq = token.IndexOf('=');
            if (eq > 0) fields[token[..eq]] = token[(eq + 1)..];
            else unreadable.Add(token);
        }
        var name = $"line {number}: {(parts.Length > 1 ? string.Join(' ', parts.Skip(1)) : "valid")}";
        if (unreadable.Count > 0)
        {
            outcomes.Add((name, parts[0], false, $"cannot read \"{string.Join(' ', unreadable)}\", use key=value"));
            continue;
        }
        var (ok, details) = RunCase(parts[0], expected, fields, reference);
        outcomes.Add((name, parts[0], ok, details));
    }
    if (outcomes.Count == 0)
    {
        Console.WriteLine("No tests to run.");
        return 0;
    }
    Console.WriteLine($"Your tests from {Path.GetFileName(path)} (reference date {Iso(reference)})\n");
    return Report(outcomes, verbose);
}

static int TestStress(int count, int? seed)
{
    var random = seed.HasValue ? new Random(seed.Value) : new Random();
    var reference = DateTime.Today;
    var codes = Cnp.Counties.Select(c => c.Code).Where(c => c != "47" && c != "48").ToArray();
    var failures = new List<(string, string, bool, string)>();
    var watch = Stopwatch.StartNew();
    for (var i = 0; i < count && failures.Count < 20; i++)
    {
        var o = new GenerateOptions
        {
            Sex = random.Next(2) == 0 ? Sex.Male : Sex.Female,
            Resident = random.Next(4) == 0,
            County = codes[random.Next(codes.Length)],
            MinAge = 18,
            MaxAge = 80,
            ReferenceDate = reference,
            Random = random,
        };
        var options = $"sex={SexText(o.Sex!.Value)} resident={Lower(o.Resident)} county={o.County} age=18-80";
        string cnp;
        try
        {
            cnp = Cnp.Generate(o);
        }
        catch (ArgumentException e)
        {
            failures.Add((options, "(none)", false, e.Message));
            continue;
        }
        var info = Cnp.Parse(cnp, reference);
        var problems = info == null
            ? [Cnp.Validate(cnp, reference).Error!.Value.ToCode()]
            : CompareFields(info, new Dictionary<string, string>
            {
                ["sex"] = SexText(o.Sex.Value), ["resident"] = Lower(o.Resident), ["county"] = o.County,
            });
        if (info != null && (info.Age < 18 || info.Age > 80)) problems.Add($"age {info.Age} outside 18-80");
        if (problems.Count > 0) failures.Add((options, cnp, false, string.Join("; ", problems)));
    }
    if (failures.Count == 0)
    {
        Console.WriteLine($"PASS: {count} generated CNPs, all valid and matching their options ({watch.ElapsedMilliseconds} ms).");
        return 0;
    }
    Report(failures, false);
    return 1;
}

// ---- interactive menu ----------------------------------------------------------------

static string Ask(string prompt, string fallback = "")
{
    Console.Write(fallback.Length > 0 ? $"{prompt} [{fallback}]: " : $"{prompt}: ");
    var line = Console.ReadLine() ?? throw new EndOfStreamException();
    line = line.Trim();
    return line.Length > 0 ? line : fallback;
}

int Menu()
{
    var actions = new (string Label, Action Run)[]
    {
        ("Validate & parse a CNP", () => Check(Ask("CNP"), null)),
        ("Generate CNPs", () =>
        {
            var sex = Ask("Sex (male/female, empty = any)");
            var o = new GenerateOptions
            {
                Sex = sex == "male" ? Sex.Male : sex == "female" ? Sex.Female : null,
                MinAge = int.Parse(Ask("Minimum age", "0"), CultureInfo.InvariantCulture),
                MaxAge = int.Parse(Ask("Maximum age", "100"), CultureInfo.InvariantCulture),
            };
            var county = Ask("County code (empty = any)");
            if (county.Length > 0) o.County = county;
            o.Resident = Ask("Foreign resident? (y/n)", "n").StartsWith('y');
            var count = int.Parse(Ask("How many", "5"), CultureInfo.InvariantCulture);
            for (var i = 0; i < count; i++) Console.WriteLine(Cnp.Generate(o));
        }),
        ("Run the shared test vectors", () => TestVectors(true)),
        ("Run your own tests (my_tests.txt)", () => TestMine(myTests, null, true)),
        ("Run the generator stress test", () => TestStress(int.Parse(Ask("How many", "10000"), CultureInfo.InvariantCulture), null)),
    };
    Console.WriteLine("Romanian CNP Validator: C# playground");
    while (true)
    {
        Console.WriteLine();
        for (var i = 0; i < actions.Length; i++) Console.WriteLine($"  {i + 1}. {actions[i].Label}");
        Console.WriteLine("  q. Quit\n");
        var choice = Ask("Choose").ToLowerInvariant();
        if (choice is "q" or "quit" or "exit") return 0;
        if (!int.TryParse(choice, out var n) || n < 1 || n > actions.Length)
        {
            Console.WriteLine("Unknown choice.");
            continue;
        }
        Console.WriteLine();
        try
        {
            actions[n - 1].Run();
        }
        catch (ArgumentException e)
        {
            Console.WriteLine($"Error: {e.Message}");
        }
    }
}

static int Usage()
{
    Console.WriteLine("""
        Usage (prefix with: dotnet run --project examples/csharp --):
          (no command)                                    interactive menu
          validate CNP [CNP ...] [--date=YYYY-MM-DD]
          generate [--sex=male|female] [--birth-date=YYYY-MM-DD]
                   [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]
          test vectors [-v]
          test mine [FILE] [--date=YYYY-MM-DD] [-v]
          test stress [--count=N] [--seed=N]
        """);
    return 2;
}
