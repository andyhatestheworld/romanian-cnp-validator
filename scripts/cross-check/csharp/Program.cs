// Cross-check runner for the C# package. See ../run.sh.
//   run_cs validate CORPUS_FILE YYYY-MM-DD
//   run_cs generate COUNT YYYY-MM-DD
using System.Globalization;
using System.Text;
using RomanianCnpValidator;

var (mode, arg) = (args[0], args[1]);
var reference = DateTime.ParseExact(args[2], "yyyy-MM-dd", CultureInfo.InvariantCulture);
var output = new StringBuilder();

if (mode == "validate")
{
    var text = File.ReadAllText(arg, new UTF8Encoding(false));
    var lines = text.Split('\n');
    foreach (var c in lines.Take(lines.Length - 1))
    {
        var r = Cnp.Validate(c, reference);
        if (!r)
        {
            output.Append(c).Append('|').Append(r.Error!.Value.ToCode()).Append('\n');
            continue;
        }
        var i = Cnp.Parse(c, reference)!;
        output.Append(CultureInfo.InvariantCulture,
            $"{c}|OK|{(i.Sex == Sex.Male ? "male" : "female")}|{i.BirthDate:yyyy-MM-dd}|{i.Age}|{(i.CenturyInferred ? 1 : 0)}|" +
            $"{(i.Resident ? 1 : 0)}|{i.County.Code}|{i.Sequence}|{i.ControlDigit}\n");
    }
}
else
{
    var random = new Random(5);
    var codes = Cnp.Counties.Select(c => c.Code).ToArray();
    var count = int.Parse(arg, CultureInfo.InvariantCulture);
    for (var k = 0; k < count; k++)
    {
        try
        {
            output.Append(Cnp.Generate(new GenerateOptions
            {
                Sex = k % 2 == 1 ? Sex.Female : Sex.Male,
                MinAge = k % 40,
                MaxAge = k % 40 + 5 + k % 90,
                County = k % 5 == 0 ? codes[k % codes.Length] : null,
                Resident = k % 3 == 0,
                ReferenceDate = reference,
                Random = random,
            })).Append('\n');
        }
        catch (ArgumentException)
        {
            // a combination that cannot exist (e.g. sector 47 for a 20-year-old)
        }
    }
}

using var stdout = Console.OpenStandardOutput();
var bytes = new UTF8Encoding(false).GetBytes(output.ToString());
stdout.Write(bytes, 0, bytes.Length);
