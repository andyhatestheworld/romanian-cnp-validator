#!/usr/bin/env bash
# Runs every check of the romanian-cnp-validator repository and prints one
# PASS/FAIL line per step, then a summary. Exit code 1 if any step failed.
#
#   bash .claude/skills/verify-all/scripts/verify_all.sh            # everything
#   bash .claude/skills/verify-all/scripts/verify_all.sh --quick    # skip the cross-check (about 1.5 minutes)
#   bash .claude/skills/verify-all/scripts/verify_all.sh --only go  # one language (js py php c cs java go rust swift)
#
# Tools are taken from the PATH, or from the portable copies in tools/ (gitignored)
# when they exist. Steps whose toolchain is missing are reported as SKIP, not PASS.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
cd "$ROOT"
QUICK=0
ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --quick) QUICK=1 ;;
    --only) ONLY="$2"; shift ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
  shift
done

LOG="$ROOT/build/verify"
mkdir -p "$LOG"
WINDOWS=0
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WINDOWS=1 ;; esac

# ---- toolchains ------------------------------------------------------------------------
pick() { # first existing executable among the arguments, else empty
  for c in "$@"; do
    if [ -x "$c" ] || command -v "$c" >/dev/null 2>&1; then echo "$c"; return; fi
  done
}
PY="$(pick python3 python)"
NODE="$(pick node)"
PHP="$(pick tools/php/php.exe php)"
DOTNET="$(pick tools/dotnet/dotnet.exe dotnet)"
GO="$(pick tools/go/bin/go.exe go)"
GOFMT="$(pick tools/go/bin/gofmt.exe gofmt)"
JAVA="$(pick java)"
if [ -d tools/rust/cargo ]; then
  export RUSTUP_HOME="$ROOT/tools/rust/rustup" CARGO_HOME="$ROOT/tools/rust/cargo"
  export PATH="$ROOT/tools/rust/cargo/bin:$PATH"
fi
CARGO="$(pick cargo)"
if [ $WINDOWS = 1 ] && [ -d "$LOCALAPPDATA/Programs/Swift" ]; then
  SW="$(cygpath -u "$LOCALAPPDATA")/Programs/Swift"
  SWV="$(ls "$SW/Toolchains" | sort -V | tail -1)"          # e.g. 6.4.3+Asserts
  RTV="${SWV%%+*}"
  export PATH="$SW/Runtimes/$RTV/usr/bin:$SW/Toolchains/$SWV/usr/bin:$PATH"
  export SDKROOT="$(cygpath -w "$SW/Platforms/$RTV/Windows.platform/Developer/SDKs/Windows.sdk")\\"
fi
SWIFT="$(pick swift)"
SWIFT_FLAGS=""
[ $WINDOWS = 1 ] && SWIFT_FLAGS="--build-system native"   # see README, Usage: Swift
export GOTOOLCHAIN=local GOTELEMETRY=off DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1

# ---- step runner -------------------------------------------------------------------------
RESULTS=()
FAILED=0
step() { # step <lang> <name> <command...>
  local lang="$1" name="$2"; shift 2
  if [ -n "$ONLY" ] && [ "$lang" != "$ONLY" ] && [ "$lang" != "all" ]; then return; fi
  local file="$LOG/$(echo "$lang-$name" | tr -cs 'A-Za-z0-9.-' '_').log"
  local start=$SECONDS
  if "$@" >"$file" 2>&1; then
    RESULTS+=("PASS  $(printf '%-6s %-38s' "$lang" "$name") $((SECONDS - start))s")
  else
    RESULTS+=("FAIL  $(printf '%-6s %-38s' "$lang" "$name") see $file")
    FAILED=1
  fi
  echo "${RESULTS[-1]}"
}
skip() {
  if [ -n "$ONLY" ] && [ "$1" != "$ONLY" ]; then return; fi
  RESULTS+=("SKIP  $(printf '%-6s %-38s' "$1" "$2") $3")
  echo "${RESULTS[-1]}"
}

hash_generated() {
  git ls-files -co --exclude-standard | grep -E \
    'counties|CountyTable|test_vectors\.inc|TestVectors\.java|tests/common/vectors\.rs|tests/vectors\.rs|VectorsTests\.swift|examples/javascript/test-vectors\.js' \
    | sort | xargs cat 2>/dev/null | "$PY" -c "import hashlib,sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())"
}
generated_is_stable() {
  local before after
  before="$(hash_generated)"
  "$PY" scripts/generate.py >/dev/null || return 1
  after="$(hash_generated)"
  [ "$before" = "$after" ] || { echo "scripts/generate.py changed generated files: commit them"; return 1; }
}
playground() { # playground <command...>: the shared vectors and my_tests.txt must pass
  "$@" test vectors && "$@" test mine --date=2026-12-01
}

# ---- repository-wide ------------------------------------------------------------------------
step all "generated files up to date" generated_is_stable
step all "README and file hygiene" "$PY" .claude/skills/update-readme/scripts/check_readme.py
step all "parity between languages" "$PY" .claude/skills/fix-across-languages/scripts/check_parity.py

# ---- JavaScript / TypeScript --------------------------------------------------------------------
if [ -n "$NODE" ]; then
  [ -d packages/javascript/node_modules ] || (cd packages/javascript && npm ci --no-audit --no-fund >/dev/null 2>&1)
  step js "typecheck" bash -c "cd packages/javascript && npx tsc --noEmit"
  step js "tests (vitest)" bash -c "cd packages/javascript && npx vitest run"
  step js "build; dist/ matches the source" bash -c "cd packages/javascript && npm run build && git diff --exit-code --stat -- dist"
else skip js "all" "node not found"; fi

# ---- Python ----------------------------------------------------------------------------------------
VPY="packages/python/.venv/Scripts/python.exe"; [ -x "$VPY" ] || VPY="packages/python/.venv/bin/python"
if [ -x "$VPY" ]; then
  step py "tests (pytest)" bash -c "cd packages/python && ${VPY#packages/python/} -m pytest -q"
  step py "mypy --strict" bash -c "cd packages/python && ${VPY#packages/python/} -m mypy"
  step py "playground" playground "$PY" examples/python/playground.py
else skip py "tests" "create packages/python/.venv with: pip install -e \".[dev]\""; fi

# ---- PHP ----------------------------------------------------------------------------------------------
if [ -n "$PHP" ] && [ -d vendor ]; then
  step php "tests (phpunit)" "$PHP" vendor/bin/phpunit -c packages/php/phpunit.xml.dist --no-progress
  step php "phpstan (max level)" "$PHP" -d memory_limit=1G vendor/bin/phpstan analyse -c packages/php/phpstan.neon.dist --no-progress
  step php "playground" playground "$PHP" examples/php/playground.php
else skip php "tests" "php or vendor/ missing (composer install)"; fi

# ---- C / C++ ----------------------------------------------------------------------------------------------
if [ $WINDOWS = 1 ]; then
  step c "build + ctest (MSVC, warnings = errors)" powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-c.ps1
elif command -v cmake >/dev/null 2>&1; then
  step c "build + ctest (warnings = errors)" bash -c "cmake -S packages/c -B build/c -DCMAKE_BUILD_TYPE=Release && cmake --build build/c && ctest --test-dir build/c --output-on-failure"
fi
CPLAY="build/c/cnp_playground"; [ -x "$CPLAY.exe" ] && CPLAY="$CPLAY.exe"
[ -x "$CPLAY" ] && step c "playground" playground "$CPLAY"

# ---- C# ----------------------------------------------------------------------------------------------------
if [ -n "$DOTNET" ]; then
  step cs "tests (xunit)" "$DOTNET" test packages/csharp/tests/RomanianCnpValidator.Tests
  step cs "playground" bash -c "'$DOTNET' build -v q --nologo examples/csharp -c Release >/dev/null && \
    '$DOTNET' examples/csharp/bin/Release/net10.0/cnp_playground.dll test vectors && \
    '$DOTNET' examples/csharp/bin/Release/net10.0/cnp_playground.dll test mine --date=2026-12-01"
else skip cs "all" ".NET SDK not found"; fi

# ---- Java ----------------------------------------------------------------------------------------------------
if [ -n "$JAVA" ]; then
  if [ $WINDOWS = 1 ]; then
    step java "mvnw verify (tests, javadoc, -Werror)" bash -c "cd packages/java && cmd //c '.\\mvnw.cmd -B -ntp -q verify'"  # cmd may not search the current folder
  else
    step java "mvnw verify (tests, javadoc, -Werror)" bash -c "cd packages/java && bash mvnw -B -ntp -q verify"
  fi
  step java "playground" playground "$JAVA" -cp packages/java/target/classes examples/java/Playground.java
else skip java "all" "java not found"; fi

# ---- Go --------------------------------------------------------------------------------------------------------
if [ -n "$GO" ]; then
  step go "gofmt" bash -c "test -z \"\$('$GOFMT' -l packages/go examples/go scripts/cross-check/go)\""
  step go "go vet" bash -c "'$GO' -C packages/go vet ./... && '$GO' -C examples/go vet ."
  step go "tests" "$GO" -C packages/go test -count=1 ./...
  step go "playground" playground "$GO" -C examples/go run .
else skip go "all" "go not found"; fi

# ---- Rust --------------------------------------------------------------------------------------------------------
if [ -n "$CARGO" ]; then
  step rust "rustfmt" bash -c "for m in packages/rust examples/rust scripts/cross-check/rust; do '$CARGO' fmt --check --manifest-path \$m/Cargo.toml || exit 1; done"
  step rust "clippy (warnings = errors)" "$CARGO" clippy -q --manifest-path packages/rust/Cargo.toml --all-targets -- -D warnings
  step rust "tests + doc tests" "$CARGO" test -q --manifest-path packages/rust/Cargo.toml
  step rust "playground" playground "$CARGO" run -q --release --manifest-path examples/rust/Cargo.toml --
else skip rust "all" "cargo not found"; fi

# ---- Swift ----------------------------------------------------------------------------------------------------------
if [ -n "$SWIFT" ]; then
  step swift "tests (XCTest)" "$SWIFT" test $SWIFT_FLAGS
  step swift "playground" bash -c "'$SWIFT' build -c release --product cnp-playground $SWIFT_FLAGS >/dev/null && \
    P=\"\$('$SWIFT' build -c release --show-bin-path $SWIFT_FLAGS | tr -d '\r')/cnp-playground\" && \
    \"\$P\" test vectors && \"\$P\" test mine --date=2026-12-01"
else skip swift "all" "swift not found"; fi

# ---- cross-check: every language against every other and the oracle ----------------------------------------------------
if [ $QUICK = 0 ] && [ -z "$ONLY" ]; then
  CRUN="build/c/cnp_cross_check"; [ -x "$CRUN.exe" ] && CRUN="$CRUN.exe"
  step all "cross-check (all languages + oracle)" env PHP="$PHP" DOTNET="$DOTNET" GO="$GO" CARGO="$CARGO" SWIFT="$SWIFT" \
    SWIFT_BUILD_FLAGS="$SWIFT_FLAGS" C_RUNNER="$CRUN" bash scripts/cross-check/run.sh
fi

echo
echo "================ summary ================"
printf '%s\n' "${RESULTS[@]}"
if [ $FAILED = 1 ]; then echo "FAIL: at least one step failed (logs in build/verify/)"; exit 1; fi
echo "PASS: every step that could run passed."
