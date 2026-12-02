# Rules for AI assistants working on this repository

- Do not add `Co-Authored-By` lines or any other AI attribution to commit messages, pull request descriptions or GitHub. The use of Claude Code is credited once, in the README section "How it was built".
- Project files use plain ASCII: no emojis, no typographic symbols (dashes, arrows, ellipsis, check marks, box drawing). Romanian diacritics are allowed only in real data, such as county names and the author's name.
- Documentation is in English.
- Every validation rule must be backed by an official source listed in the README References. If no official text covers a rule, say so in the README and make the behaviour visible in the API.
- Every language package ships: the shared test vectors, the mirrored api tests, a playground with the same commands, a runner in `scripts/cross-check`, a CI job and README sections. Run `scripts/cross-check/run.sh` after any rule change.
- Project skills live in `.claude/skills/` (index: `.claude/skills/README.md`): verify-all, fix-across-languages, add-language, update-readme, review-contribution, maintain-dependencies, triage-ci, release. Use them; run `check_parity.py` and `check_readme.py` before every commit.
