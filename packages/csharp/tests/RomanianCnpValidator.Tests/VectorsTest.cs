using System.Text.Json;
using Xunit;

namespace RomanianCnpValidator.Tests;

/// <summary>Runs the shared test vectors from spec/test-vectors.json.</summary>
public class VectorsTest
{
    private static readonly JsonElement Vectors = Load();
    private static readonly DateTime Reference = DateTime.Parse(Vectors.GetProperty("referenceDate").GetString()!);

    private static JsonElement Load()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir != null && !File.Exists(Path.Combine(dir.FullName, "spec", "test-vectors.json"))) dir = dir.Parent;
        if (dir == null) throw new FileNotFoundException("spec/test-vectors.json not found above " + AppContext.BaseDirectory);
        return JsonDocument.Parse(File.ReadAllText(Path.Combine(dir.FullName, "spec", "test-vectors.json"))).RootElement;
    }

    public static TheoryData<string, string> ValidCases()
    {
        var data = new TheoryData<string, string>();
        foreach (var c in Vectors.GetProperty("valid").EnumerateArray())
            data.Add(c.GetProperty("cnp").GetString()!, c.GetProperty("description").GetString()!);
        return data;
    }

    public static TheoryData<string, string, string> InvalidCases()
    {
        var data = new TheoryData<string, string, string>();
        foreach (var c in Vectors.GetProperty("invalid").EnumerateArray())
            data.Add(c.GetProperty("cnp").GetString()!, c.GetProperty("error").GetString()!, c.GetProperty("description").GetString()!);
        return data;
    }

    [Theory]
    [MemberData(nameof(ValidCases))]
    public void Valid(string cnp, string description)
    {
        var expected = Vectors.GetProperty("valid").EnumerateArray().First(c => c.GetProperty("cnp").GetString() == cnp)
            .GetProperty("expected");
        Assert.True(Cnp.Validate(cnp, Reference).Valid, description);
        Assert.True(Cnp.IsValid(cnp, Reference));
        var info = Cnp.Parse(cnp, Reference);
        Assert.NotNull(info);
        Assert.Equal(expected.GetProperty("sex").GetString(), info.Sex == Sex.Male ? "male" : "female");
        Assert.Equal(expected.GetProperty("birthDate").GetString(), info.BirthDate.ToString("yyyy-MM-dd"));
        Assert.Equal(expected.GetProperty("centuryInferred").GetBoolean(), info.CenturyInferred);
        Assert.Equal(expected.GetProperty("resident").GetBoolean(), info.Resident);
        Assert.Equal(expected.GetProperty("countyCode").GetString(), info.County.Code);
        Assert.Equal(expected.GetProperty("sequence").GetInt32(), info.Sequence);
    }

    [Theory]
    [MemberData(nameof(InvalidCases))]
    public void Invalid(string cnp, string error, string description)
    {
        var result = Cnp.Validate(cnp, Reference);
        Assert.False(result.Valid, description);
        Assert.Equal(error, result.Error?.ToCode());
        Assert.False(Cnp.IsValid(cnp, Reference));
        Assert.Null(Cnp.Parse(cnp, Reference));
    }
}
