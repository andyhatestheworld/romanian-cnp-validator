using System;

namespace RomanianCnpValidator
{
    /// <summary>Sex encoded in the first digit (S).</summary>
    public enum Sex
    {
        Male,
        Female,
    }

    /// <summary>What a JJ code refers to.</summary>
    public enum CountyType
    {
        County,
        Municipality,
        Sector,
        National,
    }

    /// <summary>
    /// Reason a CNP was rejected. The checks run in this order.
    /// <see cref="CnpErrorExtensions.ToCode"/> gives the code shared by every language package.
    /// </summary>
    public enum CnpError
    {
        NotAString,
        InvalidLength,
        NonDigit,
        InvalidSexDigit,
        NifNotCnp,
        InvalidDate,
        FutureDate,
        InvalidCounty,
        CountyNotValidForDate,
        InvalidSequence,
        InvalidControlDigit,
    }

    /// <summary>Codes and messages for <see cref="CnpError"/>.</summary>
    public static class CnpErrorExtensions
    {
        /// <summary>The code shared by every language package, e.g. "INVALID_DATE".</summary>
        public static string ToCode(this CnpError error) => error switch
        {
            CnpError.NotAString => "NOT_A_STRING",
            CnpError.InvalidLength => "INVALID_LENGTH",
            CnpError.NonDigit => "NON_DIGIT",
            CnpError.InvalidSexDigit => "INVALID_SEX_DIGIT",
            CnpError.NifNotCnp => "NIF_NOT_CNP",
            CnpError.InvalidDate => "INVALID_DATE",
            CnpError.FutureDate => "FUTURE_DATE",
            CnpError.InvalidCounty => "INVALID_COUNTY",
            CnpError.CountyNotValidForDate => "COUNTY_NOT_VALID_FOR_DATE",
            CnpError.InvalidSequence => "INVALID_SEQUENCE",
            CnpError.InvalidControlDigit => "INVALID_CONTROL_DIGIT",
            _ => throw new ArgumentOutOfRangeException(nameof(error)),
        };

        /// <summary>Human-readable explanation.</summary>
        public static string Message(this CnpError error) => error switch
        {
            CnpError.NotAString => "A CNP must be passed as a string.",
            CnpError.InvalidLength => "A CNP has exactly 13 digits.",
            CnpError.NonDigit => "A CNP contains only the digits 0-9 (no spaces or separators).",
            CnpError.InvalidSexDigit => "The first digit (S) must be between 1 and 8.",
            CnpError.NifNotCnp => "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.",
            CnpError.InvalidDate => "Digits 2-7 (YYMMDD) are not a real calendar date.",
            CnpError.FutureDate => "The birth date is in the future.",
            CnpError.InvalidCounty => "Digits 8-9 (JJ) are not a known county code.",
            CnpError.CountyNotValidForDate => "This county code was no longer in use on the encoded birth date.",
            CnpError.InvalidSequence => "Digits 10-12 (NNN) must be between 001 and 999.",
            CnpError.InvalidControlDigit => "The control digit (last digit) does not match.",
            _ => throw new ArgumentOutOfRangeException(nameof(error)),
        };
    }

    /// <summary>One entry of the JJ (county) table.</summary>
    /// <param name="Code">Two-digit code, exactly as it appears in the CNP (e.g. "01", "41", "70").</param>
    /// <param name="Name">Romanian name with correct diacritics.</param>
    /// <param name="Iso3166_2">ISO 3166-2 subdivision code, or null for the national code 70.</param>
    /// <param name="Type">What the code refers to.</param>
    /// <param name="ValidUntil">Last birth date (inclusive) for which the code can appear, or null if open-ended.</param>
    public sealed record County(string Code, string Name, string? Iso3166_2, CountyType Type, DateTime? ValidUntil);

    /// <summary>Outcome of <see cref="Cnp.Validate"/>. Converts to <c>true</c> when the CNP is valid.</summary>
    public sealed record ValidationResult(bool Valid, CnpError? Error = null, string? Message = null)
    {
        /// <summary>True when the CNP is valid.</summary>
        public static implicit operator bool(ValidationResult result) => result.Valid;
    }

    /// <summary>Everything a valid CNP encodes.</summary>
    /// <param name="Value">The CNP itself.</param>
    /// <param name="Sex">Sex encoded in the first digit.</param>
    /// <param name="BirthDate">Birth date (time 00:00, <see cref="DateTimeKind.Unspecified"/>).</param>
    /// <param name="Age">Full years at the reference date.</param>
    /// <param name="CenturyInferred">True for foreign residents (S = 7/8): the CNP does not encode the century,
    /// so the year is the most recent one that is not in the future.</param>
    /// <param name="Resident">True when S is 7 or 8 (foreign citizen residing in Romania).</param>
    /// <param name="County">The JJ entry.</param>
    /// <param name="Sequence">NNN, 1 to 999.</param>
    /// <param name="ControlDigit">C, 0 to 9.</param>
    public sealed record CnpInfo(
        string Value,
        Sex Sex,
        DateTime BirthDate,
        int Age,
        bool CenturyInferred,
        bool Resident,
        County County,
        int Sequence,
        int ControlDigit);

    /// <summary>Preferences for <see cref="Cnp.Generate"/>. Every property you leave unset is random.</summary>
    public sealed class GenerateOptions
    {
        /// <summary>Random when null.</summary>
        public Sex? Sex { get; set; }

        /// <summary>Exact birth date (the time is ignored). Overrides <see cref="MinAge"/> / <see cref="MaxAge"/>.</summary>
        public DateTime? BirthDate { get; set; }

        /// <summary>Minimum age in full years at the reference date. Default 0.</summary>
        public int MinAge { get; set; }

        /// <summary>Maximum age in full years at the reference date. Default 100.</summary>
        public int MaxAge { get; set; } = 100;

        /// <summary>Two-digit JJ code, e.g. "12" for Cluj. Default: a random code valid for the birth date (never "70").</summary>
        public string? County { get; set; }

        /// <summary>Generate a foreign-resident CNP (S = 7/8).</summary>
        public bool Resident { get; set; }

        /// <summary>NNN, 1 to 999. Random when null.</summary>
        public int? Sequence { get; set; }

        /// <summary>The "today" used for ages. Today when null.</summary>
        public DateTime? ReferenceDate { get; set; }

        /// <summary>Source of randomness; pass <c>new Random(seed)</c> for reproducible mock data.</summary>
        public Random? Random { get; set; }
    }
}

#if !NET5_0_OR_GREATER
namespace System.Runtime.CompilerServices
{
    // Lets records compile on netstandard2.0.
    internal static class IsExternalInit
    {
    }
}
#endif
