---
name: triage-ci
description: How to diagnose and fix a failing GitHub Actions run of romanian-cnp-validator (CI, Pages, Release or Yearly review): read the failing job's log with the GitHub CLI, decide whether the cause is the code, the runner image, a tool or action version, a registry or repository setting, and fix it with the fewest pushes. Use it whenever the user says CI is red, a job or workflow failed, a badge shows "failing", a Dependabot pull request fails, a release did not publish, Pages did not deploy, or pastes a GitHub Actions log or annotation, even for a warning such as a deprecation notice.
---

# Triage a red CI run

CI runs about 33 jobs across nine languages, three operating systems and several language
versions. When something fails, the code is usually fine: in practice most failures come
from the environment (a new runner image, a retired language version, a registry setting).
Find which kind it is before changing anything, and batch the fixes: every push re-runs
everything, and macOS jobs can wait a long time for a free runner.

## 1. Read the failure

The GitHub CLI is in `tools/gh/bin/gh` (the user is logged in). Logs contain terminal colour
codes: pass `--allow-escape-sequences` and strip them.

```bash
G=tools/gh/bin/gh
$G run list --limit 5                                   # find the run
$G run view <run-id> --json jobs --jq '.jobs[] | "\(.conclusion)\t\(.name)\t\(.databaseId)"'
$G api repos/andyhatestheworld/romanian-cnp-validator/actions/jobs/<job-id>/logs \
  --allow-escape-sequences | sed 's/\x1b\[[0-9;]*m//g' | grep -i -B3 -A12 "error\|fail"
```

A job marked `cancelled` usually is not broken: in a matrix with fail-fast, one failure
cancels its siblings. Look for the first real `failure`. A GitHub log server answering
"ServerBusy / HTTP 503" is temporary: retry a minute later.

## 2. Classify

| Symptom in the log | Kind | Where to fix |
|---|---|---|
| A test, assertion, compiler or linter error in our files | code | fix-across-languages skill (the same bug is likely in every package); verify-all locally |
| "version X was not found for Ubuntu NN.NN", an action saying "Ubuntu NN.NN is not supported" | runner image moved (`ubuntu-latest` changed) | pin that job to the previous image (`ubuntu-24.04`) with a comment, or drop an end-of-life version (maintain-dependencies skill; raising a minimum needs the user) |
| "Node.js 20 is deprecated", "set-output is deprecated" (annotations, job still green) | action too old | update the action's major version; `python .claude/skills/maintain-dependencies/scripts/check_versions.py` lists them |
| `Generated data is up to date` fails | someone edited a generated file or forgot `python scripts/generate.py` | run the generator, commit the result |
| `dist/ matches the source` fails | JavaScript changed without rebuilding | `npm run build` in `packages/javascript`, commit `dist/` |
| Cross-language check differs | two packages disagree on some input | the diff names the input; fix-across-languages skill |
| Pages: "Get Pages site failed", "Not Found" | Pages not enabled, or the repository is private on a free plan | Settings > Pages > Source: GitHub Actions; Pages needs a public repository |
| Pages did not run at all after a push | `pages.yml` has path filters, and a push of a new branch is compared with the default branch | run it by hand: `gh workflow run pages.yml` |
| Release: "No Trusted Publishing config found", "no matching policy" | the registry's trusted publisher entry is missing or differs | release skill, `references/registries.md` (owner, repository, `release.yml`, no environment) |
| Maven: "Could not find a public key by the key fingerprint" | the GPG public key is new or missing on the keyservers | release skill pitfalls: upload over HTTPS, wait, re-run |
| Job queued for a long time, only on macOS | busy macOS runners | nothing to fix; wait. Do not cancel and re-push repeatedly |

## 3. Fix with few pushes

- Reproduce code failures locally first: `bash .claude/skills/verify-all/scripts/verify_all.sh --only <lang>`.
- Collect every fix for the run, then push once. If an old run is still waiting only for
  macOS and a new push will re-test the same thing, cancel the old run (`gh run cancel <id>`).
- For the Release workflow, use "Re-run failed jobs" (`gh run rerun <id> --failed`): jobs whose
  version is already on their registry skip themselves. Never move a pushed tag.
- Keep a comment next to every workaround (a pinned image, a skipped step) saying why, so the
  yearly review can remove it when it is no longer needed.

## 4. Report

Say which job failed, the cause in one sentence, its kind from the table, what you changed,
and the result of the new run. If the fix needs the user (a registry form, a secret, a
version decision), say exactly what and where, and stop there.
