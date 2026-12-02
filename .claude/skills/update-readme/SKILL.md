---
name: update-readme
description: How to edit the README.md (and the package READMEs) of romanian-cnp-validator without breaking its standards. It must stay in plain ASCII and in English, keep its section structure and working anchors, cite an official source for every CNP rule, avoid language counts that go stale, and contain only code examples that were actually run with their real output. Use it for any README or documentation change, such as adding a language section, documenting a rule or edge case, adding a reference, rewording, fixing a typo, or updating install or playground instructions, and before committing anything that touched a .md file.
---

# Editing the README

The README is the project's front page and part of the author's CV. Readers trust it
because every claim is checkable: rules cite official sources, and examples show real
outputs. Keep it that way. A wrong output in an example costs more credibility than
a missing example.

## House rules (and why)

- **English, plain ASCII.** No emojis, en/em dashes, arrows, ellipsis characters, check marks
  or box-drawing characters. Use `-`, `->`, `...` and `+--` trees instead. Romanian letters
  (ă â î ș ț) are fine only inside real data, such as county names or the author's name.
  The author asked for this, and it keeps diffs and terminals clean.
- **No hard-coded counts** of languages or packages ("all seven packages"). They went stale
  twice. Write "every package", "all of them", or list the languages explicitly where a
  list is needed.
- **Every CNP rule cites an official source** from the References (legislatie.just.ro,
  mai.gov.ro, igi.mai.gov.ro, ANAF, PRADO) with `[[n](#ref-n)]`. If no official text
  covers a behaviour, say so plainly and point to how the API exposes the uncertainty,
  as `centuryInferred` does.
- **Examples are executed, not imagined.** Before adding or changing a code example, run it
  against the local package and paste the real output into the comment. Use fixed
  inputs and, where output depends on today, a fixed reference date, or say "(on 2026-12-01)".
- **Credit line.** "How it was built" mentions Claude Code once and nothing more. Commits and
  PRs carry no AI attribution (CLAUDE.md).
- **Commands are copy-paste ready** for the reader's shell. Windows-only quirks
  (`--build-system native` for Swift, `scripts/build-c.ps1`, portable tools) go in a clearly
  marked "On Windows" note, not in the main command.

## Structure

Keep this order. Each language appears in every place marked (L); the add-language
skill's checklist lists them.

1. Title, one-line pitch, star note, the problem statement
2. What's in it: the feature table and the language table (L)
3. Use it now (CDN): JavaScript only
4. Install: commands (L), platform bullets (L), naming conventions (L)
5. Try it in 30 seconds: the playgrounds table (L) and the sentence listing the terminal playgrounds (L)
6. Usage: <Language>, in the same order as the language table (L), each with its "Try it in your terminal" subsection
7. How a CNP works
8. Edge cases, and where the rules come from
9. Generated CNPs and personal data
10. Project structure, then Cross-language check (L in the step-3 list)
11. Contributing (L test command)
12. How it was built
13. License
14. References: `<a id="ref-n"></a>` entries, numbered, each with the act or page and a link

Headings are link targets. Renaming one means updating every `](#slug)` that points
to it (GitHub slug: lower case, punctuation removed, spaces become `-`; a repeated
heading gets `-1`, `-2`).

## Check before you finish

```bash
python .claude/skills/update-readme/scripts/check_readme.py
```

It checks every tracked file for forbidden characters, plus the README's anchors,
references, local links, code fences and hard-coded counts. It must print `PASS`.
For a bigger change, also run `bash .claude/skills/verify-all/scripts/verify_all.sh --quick`.

When you report, quote what you changed in one or two lines per section and say
which examples you executed. If a statement could not be verified (an official page
was unreachable, a platform you cannot run), say that instead of guessing.
