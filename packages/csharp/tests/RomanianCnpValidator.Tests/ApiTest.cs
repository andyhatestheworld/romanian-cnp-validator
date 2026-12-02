// Mirrors packages/python/tests/test_api.py, packages/javascript/test/api.test.ts,
// packages/php/tests/ApiTest.php and packages/c/tests/test_cpp.cpp one-to-one: keep the files in sync.
using Xunit;

namespace RomanianCnpValidator.Tests;

public class ApiTest
{
    private static readonly DateTime Ref = new(2026, 12, 1);

    // ---- ComputeControlDigit ---------------------------------------------------------

    [Fact]
    public void ControlDigitAppliesTheWeights()
    {
        // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
        Assert.Equal("279146358279", Cnp.ControlKey);
        Assert.Equal(3, Cnp.ComputeControlDigit("190010112001"));
    }

    [Fact]
    public void ControlDigitRemainder10Becomes1() => Assert.Equal(1, Cnp.ComputeControlDigit("190010112003"));

    [Theory]
    [InlineData("19001011200")]
    [InlineData("1900101120011")]
    [InlineData("19001011200A")]
    [InlineData(null)]
    public void ControlDigitRejectsAnythingBut12Digits(string? bad) =>
        Assert.ThrowsAny<ArgumentException>(() => Cnp.ComputeControlDigit(bad!));

    // ---- Validate / IsValid ------------------------------------------------------------

    [Theory]
    [InlineData("Validate")]
    [InlineData("IsValid")]
    [InlineData("Parse")]
    public void RejectsNull(string method)
    {
        switch (method)
        {
            case "Validate": Assert.Equal(CnpError.NotAString, Cnp.Validate(null).Error); break;
            case "IsValid": Assert.False(Cnp.IsValid(null)); break;
            default: Assert.Null(Cnp.Parse(null)); break;
        }
    }

    [Fact]
    public void ResultHasValidFlagErrorAndMessage()
    {
        Assert.True(Cnp.Validate("1900101120013", Ref));
        var result = Cnp.Validate("1900101120014", Ref);
        Assert.False(result);
        Assert.Contains("control digit", result.Message);
        Assert.Equal("INVALID_CONTROL_DIGIT", result.Error?.ToCode());
    }

    [Fact]
    public void ReferenceDateAcceptsDateTime() => Assert.True(Cnp.IsValid("5000229400502", new DateTime(2026, 12, 1)));

    // The other languages also accept a "YYYY-MM-DD" string here and reject malformed ones.
    // DateTime cannot be malformed, so these four check that only the date part counts.
    [Theory]
    [InlineData(0, 0, DateTimeKind.Unspecified)]
    [InlineData(23, 59, DateTimeKind.Unspecified)]
    [InlineData(12, 0, DateTimeKind.Utc)]
    [InlineData(23, 59, DateTimeKind.Local)]
    public void ReferenceDateIgnoresTimeAndKind(int hour, int minute, DateTimeKind kind)
    {
        var reference = new DateTime(2026, 12, 1, hour, minute, 0, kind);
        Assert.Equal(40, Cnp.Parse("2851231431232", reference)!.Age);
        Assert.Equal(CnpError.FutureDate, Cnp.Validate("5261202120014", reference).Error);
    }

    [Fact]
    public void DefaultReferenceDateIsToday() => Assert.True(Cnp.IsValid(Cnp.Generate()));

    // ---- Parse --------------------------------------------------------------------------

    [Fact]
    public void ParseReturnsEveryComponent()
    {
        var info = Cnp.Parse("2851231431232", Ref);
        Assert.NotNull(info);
        Assert.Equal("2851231431232", info.Value);
        Assert.Equal(Sex.Female, info.Sex);
        Assert.Equal(new DateTime(1985, 12, 31), info.BirthDate);
        Assert.Equal(40, info.Age);
        Assert.False(info.CenturyInferred);
        Assert.False(info.Resident);
        Assert.Same(Cnp.GetCounty("43"), info.County);
        Assert.Equal("București, Sectorul 3", info.County.Name);
        Assert.Equal(123, info.Sequence);
        Assert.Equal(2, info.ControlDigit);
        Assert.True(Cnp.TryParse("2851231431232", out var same, Ref));
        Assert.Equal(info, same);
    }

    [Fact]
    public void AgeAroundTheBirthday()
    {
        Assert.Equal(36, Cnp.Parse("1900101120013", new DateTime(2026, 12, 31))!.Age);
        Assert.Equal(37, Cnp.Parse("1900101120013", new DateTime(2027, 1, 1))!.Age);
    }

    [Fact]
    public void NationalCode70()
    {
        var county = Cnp.Parse("6240615700018", Ref)!.County;
        Assert.Equal(("70", CountyType.National, (string?)null), (county.Code, county.Type, county.Iso3166_2));
    }

    [Fact]
    public void ParseResultIsImmutable()
    {
        var info = Cnp.Parse("1900101120013", Ref)!;
        var changed = info with { Sex = Sex.Female }; // records only allow non-destructive copies
        Assert.Equal(Sex.Male, info.Sex);
        Assert.Equal(Sex.Female, changed.Sex);
    }

    // ---- counties ------------------------------------------------------------------------

    [Fact]
    public void CountyTable()
    {
        Assert.Equal(51, Cnp.Counties.Count);
        Assert.Equal(41, Cnp.Counties.Count(c => c.Type == CountyType.County));
        Assert.Equal(new DateTime(1979, 8, 3), Cnp.GetCounty("47")!.ValidUntil);
        Assert.Null(Cnp.GetCounty("99"));
    }

    [Fact]
    public void CountyTableCannotBeModified() =>
        Assert.Throws<NotSupportedException>(() => ((IList<County>)Cnp.Counties)[0] = Cnp.Counties[1]);

    // ---- Generate --------------------------------------------------------------------------

    [Fact]
    public void GenerateProperty()
    {
        var random = new Random(42);
        for (var i = 0; i < 5000; i++)
        {
            var resident = i % 4 == 0;
            var sex = i % 2 == 0 ? Sex.Male : Sex.Female;
            var cnp = Cnp.Generate(new GenerateOptions
            {
                Sex = sex, Resident = resident, MaxAge = resident ? 99 : 120, ReferenceDate = Ref, Random = random,
            });
            var info = Cnp.Parse(cnp, Ref);
            Assert.NotNull(info);
            Assert.Equal(sex, info.Sex);
            Assert.Equal(resident, info.Resident);
            Assert.NotEqual("70", info.County.Code);
        }
    }

    [Fact]
    public void GenerateIsReproducibleWithASeed()
    {
        string[] Run()
        {
            var o = new GenerateOptions { ReferenceDate = Ref, Random = new Random(7) };
            return [Cnp.Generate(o), Cnp.Generate(o), Cnp.Generate(o)];
        }
        Assert.Equal(Run(), Run());
    }

    [Fact]
    public void GenerateExactOptions()
    {
        var cnp = Cnp.Generate(new GenerateOptions
        {
            Sex = Sex.Female, BirthDate = new DateTime(2000, 2, 29), County = "12", Sequence = 7, ReferenceDate = Ref,
        });
        Assert.Equal("600022912007", cnp[..12]);
        Assert.Equal(new DateTime(2000, 2, 29), Cnp.Parse(cnp, Ref)!.BirthDate);
    }

    [Fact]
    public void GenerateAgeRange()
    {
        var o = new GenerateOptions { MinAge = 18, MaxAge = 25, ReferenceDate = Ref, Random = new Random(7) };
        for (var i = 0; i < 1000; i++)
        {
            var info = Cnp.Parse(Cnp.Generate(o), Ref);
            Assert.NotNull(info);
            Assert.InRange(info.Age, 18, 25);
        }
    }

    [Theory]
    [InlineData(Sex.Male, 1850, false, '3')]
    [InlineData(Sex.Female, 1950, false, '2')]
    [InlineData(Sex.Male, 2010, false, '5')]
    [InlineData(Sex.Female, 2010, true, '8')]
    public void GenerateCenturyDigit(Sex sex, int year, bool resident, char firstDigit) =>
        Assert.Equal(firstDigit, Cnp.Generate(new GenerateOptions
        {
            Sex = sex, BirthDate = new DateTime(year, 6, 1), Resident = resident, ReferenceDate = Ref,
        })[0]);

    [Fact]
    public void GenerateDefunctSectors()
    {
        Assert.True(Cnp.IsValid(Cnp.Generate(new GenerateOptions
        {
            BirthDate = new DateTime(1979, 8, 3), County = "48", ReferenceDate = Ref,
        }), Ref));
        // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
        var random = new GenerateOptions { County = "47", ReferenceDate = Ref, Random = new Random(3) };
        for (var i = 0; i < 200; i++) Assert.True(Cnp.IsValid(Cnp.Generate(random), Ref));
        random.MaxAge = 30;
        Assert.Contains("Could not generate", Assert.Throws<ArgumentException>(() => Cnp.Generate(random)).Message);
        var e = Assert.Throws<ArgumentException>(() => Cnp.Generate(new GenerateOptions
        {
            BirthDate = new DateTime(1979, 8, 4), County = "47", ReferenceDate = Ref,
        }));
        Assert.Contains("1979-08-03", e.Message);
    }

    [Fact]
    public void GenerateRefusesResidentDatesThatCannotRoundTrip()
    {
        // The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
        foreach (var county in new[] { null, "47" })
        {
            var e = Assert.Throws<ArgumentException>(() => Cnp.Generate(new GenerateOptions
            {
                Resident = true, BirthDate = new DateTime(1920, 1, 1), County = county, ReferenceDate = Ref,
            }));
            Assert.Contains("2020-01-01", e.Message);
        }
    }

    public static TheoryData<string, GenerateOptions> BadOptions() => new()
    {
        { "unknown county", new GenerateOptions { County = "99" } },
        { "sequence 0", new GenerateOptions { Sequence = 0 } },
        { "sequence 1000", new GenerateOptions { Sequence = 1000 } },
        { "min age above max age", new GenerateOptions { MinAge = 30, MaxAge = 20 } },
        { "birth date after reference date", new GenerateOptions { BirthDate = new DateTime(2030, 1, 1), ReferenceDate = Ref } },
        { "birth year before 1800", new GenerateOptions { BirthDate = new DateTime(1799, 12, 31), ReferenceDate = new DateTime(1850, 1, 1) } },
        { "unknown sex", new GenerateOptions { Sex = (Sex)5 } },
    };

    [Theory]
    [MemberData(nameof(BadOptions))]
    public void GenerateRejectsBadOptions(string label, GenerateOptions options) =>
        Assert.Throws<ArgumentException>(() => { _ = label; Cnp.Generate(options); });
}
