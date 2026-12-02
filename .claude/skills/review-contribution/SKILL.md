---
name: review-contribution
description: How to review a pull request, patch or branch from another contributor to romanian-cnp-validator, as the maintainer would. It checks the project rules (official sources, ASCII, no AI attribution), parity across all language packages, shared test vectors, README accuracy, generated files and the full test suite, then writes a verdict with concrete requested changes. Use it whenever the user asks to review, check or merge a PR, a patch, a fork, a branch or "someone's contribution", pastes a PR link or number, or asks "is this change ok", even for a one-line or docs-only change.
---

# Reviewing a contribution

Contributors usually fix one language, or add a rule they believe is right.
The maintainer's job is to ask four questions, in this order:
1. Is the behaviour right, by an official source?
2. Is it the same in every package?
3. Is it tested?
4. Does it keep the project's rules?

A friendly, specific review gets a better second version than a silent rejection.

## 1. Get the change without touching the user's work

- **GitHub PR:**
  - read it with `gh pr view <n>` and `gh pr diff <n>`;
  - for checks, use `gh pr checkout <n>` in a separate worktree
    (`git worktree add ../cnp-review-<n>`), so the main checkout stays clean.
- **Patch file or fork branch:** apply it in a separate worktree as well.
- **Never run the contributor's scripts before reading them.** That covers new CI steps,
  `postinstall` hooks, `build.rs`, Makefiles and generators. A PR can carry code that runs on install.
  Check `.github/workflows/` changes with extra care: they run with the repository's permissions.

## 2. Classify the change

| Kind | Examples | What it must include |
|---|---|---|
| Rule change | new county code, date limit, control digit, sex digit | official source + vector + all packages + README edge case |
| Bug fix in one package | wrong parse in Go only | a vector or test that failed before; check the other packages for the same bug |
| Generator change | new option, age range | same option and name in every package, safety net kept, mirrored test |
| Docs only | typo, wording | ASCII, anchors, no invented outputs |
| Tooling/CI | workflow, build config | no weaker checks, no secrets, pinned actions |
| New language | Ruby, Kotlin | everything in the add-language skill checklist |

## 3. Check, in order

1. **Source.** A rule change needs an official source: legislatie.just.ro, mai.gov.ro,
   igi.mai.gov.ro, ANAF or PRADO. Blogs, Wikipedia, other validators and "my CNP is like this"
   are not enough. Open the cited text and confirm that it says what the PR claims. If no
   official text covers the case, the behaviour must be visible in the API (as `centuryInferred` is)
   and documented as such.
2. **Spec and vectors.** Behaviour changes come with a new or changed entry in
   `spec/test-vectors.json` or `spec/counties.json`, and with the output of `python scripts/generate.py`.
   Generated files must not be edited by hand: the first verify step catches this.
3. **Parity.** `python .claude/skills/fix-across-languages/scripts/check_parity.py`, then read the
   diff of each package against `fix-across-languages/references/package-map.md`. A change in
   one package only is incomplete. Say which packages are missing, and offer to port it
   (fix-across-languages skill) if the user agrees.
4. **Project rules (CLAUDE.md).**
   - ASCII and links: `python .claude/skills/update-readme/scripts/check_readme.py`.
   - No `Co-Authored-By` for AI tools, and no AI attribution, in commits or the PR body: `git log --format=%B <base>..HEAD`.
   - Nothing that looks copied from other projects' code with an incompatible license.
5. **Tests and everything else.** `bash .claude/skills/verify-all/scripts/verify_all.sh`
   (verify-all skill). Then compare with CI on the PR: `gh pr checks <n>`.
6. **Quality.**
   - The code looks like the surrounding code: the same names and comment style.
   - No new runtime dependencies (every package is zero-dependency).
   - No public API break without a reason.
   - README examples were actually run: re-run one or two.

## 4. Write the review

Use this template:

```
Verdict: approve | request changes | needs discussion

What it does: <one sentence>

Checks: source <ok/missing>, vectors <ok/missing>, parity <ok / missing in X, Y>,
rules <ok/problem>, verify-all <pass/fail: step>, CI <pass/fail>

Requested changes:
1. <file:line> - <what and why, with the rule or source>
...

Nice to have (not blocking):
- ...
```

Show it to the user first. Post it (`gh pr review <n> --comment|--approve|--request-changes -F file`)
and merge only after the user says so. Posting speaks in the user's name, and merging is the
maintainer's decision. Remove the review worktree afterwards (`git worktree remove`).
