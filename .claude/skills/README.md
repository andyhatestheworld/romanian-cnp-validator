# Project skills

Claude Code discovers these skills automatically. Each skill is a folder with a
`SKILL.md` (when and how to use it) plus scripts or references. The scripts are
plain Python 3 (standard library) or bash, so a human can run them too.

| Skill | Use it when | Script |
|---|---|---|
| `verify-all` | Before any commit, after any change; "does everything still pass?" | `verify-all/scripts/verify_all.sh [--quick] [--only <lang>]` |
| `fix-across-languages` | A bug fix or rule change that must land in every package | `fix-across-languages/scripts/check_parity.py` |
| `add-language` | Adding a new language package, for example one that users ask for | checklist in `add-language/references/checklist.md` |
| `update-readme` | Any README or documentation edit | `update-readme/scripts/check_readme.py` |
| `review-contribution` | Reviewing a PR, patch or branch from someone else | uses the scripts above |
| `maintain-dependencies` | Dev dependency and CI matrix updates, deprecated actions, yearly check of the official rules (Dependabot, a monthly CI run and a yearly issue do the routine part) | `maintain-dependencies/scripts/check_versions.py` |
| `triage-ci` | A red or stuck GitHub Actions run: CI, Pages, Release or a Dependabot PR | uses `tools/gh` and the scripts above |
| `release` | Version bumps, tags, first push, publishing to registries | `release/scripts/bump_version.py X.Y.Z [--check]` |

Quick checks (seconds):

```bash
python .claude/skills/fix-across-languages/scripts/check_parity.py
python .claude/skills/update-readme/scripts/check_readme.py
```

Full check (several minutes; logs in `build/verify/`):

```bash
bash .claude/skills/verify-all/scripts/verify_all.sh
```

When a rule in `CLAUDE.md` or the package layout changes, update the skill and
its script in the same commit, so the checks keep matching the project.
