# Phase 2 baseline record

This file records exactly what Phase 2 starts from. The latest `main` commit SHA, CI result, golden facts and saved-results fingerprint were verified and recorded on 2026-11-21. The scope and verification limits are documented below. **Do not merge PR1 until the documentation has been reviewed, the remaining decisions are accepted, and step 5 confirms that only the two intended documentation files changed.**

## 1. Baseline

| Item | Value | Status |
|---|---|---|
| Repository | `Unknown07-cpu-sys/meteorwatch-dashboard` (public), branch `main` | Verified 2026-11-08 |
| Commits on `main` | 149 | Verified 2026-11-08 |
| **Latest commit SHA (full 40 characters)** | `4fb644ba11d580573f5b69128f75ed6b24ede7c7` | Verified 2026-11-21 on `origin/main`; matches the PR1 branch point |
| Commit named in the Phase 2 brief | `4fb644ba11d580573f5b69128f75ed6b24ede7c7` | Confirmed to be the latest commit on `origin/main` on 2026-11-21 |
| **CI on that SHA** (Python 3.11, Python 3.12, browser) | `success` — run #18; all three jobs passed | Verified 2026-11-21 on `main`; [Actions run #18](https://github.com/Unknown07-cpu-sys/meteorwatch-dashboard/actions/runs/41292441089) |
| Golden facts | records 1,074; assessed 360; baseline flags 44; forest flags 18 | PASS on current `main` (verified 2026-11-21 using the CSV on the checked-out commit) |
| Saved-detector-results fingerprint | `092b484a19ab6109ef458020443dfe84d16c8642b545328f36293926d7c1bc9c` | Recomputed using the section 3 canonical procedure on the reviewed-build CSV and current `main`; CSV Git blob SHA `d11677887c6657f8091b7b16a5e96bbfa752b446` is identical in both. Verified 2026-11-21. |
| Catalogue span | 1988-04-15 03:03:10 to 2026-10-04 03:14:45 GMT; 0 duplicate GMT timestamps | Current `main` CSV; its Git blob SHA matches the reviewed build, verified 2026-11-21 |

**Fingerprint scope.** The saved-detector-results fingerprint is a canonical content fingerprint over each row's GMT timestamp, saved baseline flag, saved forest flag, saved forest score (`repr(float(score))`) and review status. It is not the SHA-256 fingerprint of the future detector-reference artifact. Those artifact fingerprints are separate and do not hash detector scores.

**Fingerprint correction (2026-11-21):** the original archived value `e0726ca49cac1a936e0db3fba71d24f6ea02a30e74e3016b3f83b1301da91ff4` did not match the reviewed-build CSV. The reviewed-build CSV and `main` CSV have the same Git blob SHA `d11677887c6657f8091b7b16a5e96bbfa752b446`; the canonical procedure in step 3 produces `092b484a19ab6109ef458020443dfe84d16c8642b545328f36293926d7c1bc9c` for both. No saved-detector-result differences were found.

## 2. What was and was not verified against `main`

| Item on `main` | Read? | What it showed |
|---|---|---|
| Root file listing | Yes | `.devcontainer`, `.github/workflows`, `.streamlit`, `data`, `docs`, `meteorwatch`, `tests`, `.gitignore`, `CHANGELOG.md`, `README.md`, `app.py`, `requirements-dev.txt`, `requirements.txt` |
| `README.md` | Yes, in full | Matches the reviewed build. Says "Python 3.10 or later". Project layout lists `docs/PHASE1_REVIEW.md` and does not mention the display-table helper. |
| `app.py` | Yes, about the first 1,000 of 1,256 lines | Same structure as the reviewed build, plus the display-table helper (`ui.prepare_display_table`), `apply_energy_floor`, the AI endpoint allowlist, and the `METEORWATCH_DATA` override. The last roughly 250 lines were not read. |
| `requirements.txt` | Yes | Seven lines: `streamlit>=1.39`, `pandas>=2.0`, `numpy`, `plotly`, `requests`, `google-genai`, `XlsxWriter`. No scikit-learn. Same as the reviewed build. |
| `requirements-dev.txt` | Yes | Four lines: a comment, `-r requirements.txt`, `openpyxl`, `playwright`. No scikit-learn. Same as the reviewed build. |
| `CHANGELOG.md` | Yes (earlier in the same session) | Ends at the Phase 1 review fixes; does not mention the display-table helper. |
| `.github/workflows/tests.yml`, `data/*.csv`, `tests/`, `meteorwatch/`, `docs/`, `.devcontainer/`, `.streamlit/` | **No** | Directory pages are blocked to automated readers. For these, the Phase 1 reviewed build was used as a stand-in. |
| Latest commit, Actions runs | **No** | Blocked. See section 3. |

## 3. Record the baseline

Run everything in **Windows PowerShell** (5.1 or PowerShell 7), from the repository root. Paste **one block at a time** and read its output before moving on.

**Safety rules for this procedure**
1. No branch switch happens until the clean-working-tree check (step 0a) has passed.
2. No command here discards your work. There is no reset, restore, clean, forced delete or force-push. If a safety check fails, the block prints a warning and changes nothing.
3. `main` is updated by **fast-forward only**.
4. A block that depends on an earlier one checks that the earlier one passed in the same window, and does nothing if it did not. If you open a new window, start again at step 0a.

**Before you start**
- Git 2.23 or later is needed for `git switch`. Check with `git --version`.
- Windows PowerShell 5.1 prints some normal Git messages in red as if they were errors (for example "Switched to a new branch"). Go by the warnings printed below and by the branch name shown, not by the colour.
- If your project uses a virtual environment, activate it first, so the same packages as CI are used.
- If a command behaves differently on your machine, stop and report it. Do not work around a safety check.

### Step 0: pre-flight, update `main`, create the PR1 branch

**0a. Pre-flight. Continue only if this prints "Working tree clean."** It stops on uncommitted or untracked changes, on a merge, rebase or cherry-pick in progress, and on a detached HEAD.

```powershell
$preflight = $false
$inside = git rev-parse --is-inside-work-tree 2>$null
if ($inside -ne "true") {
    Write-Warning "This folder is not a Git repository. Open PowerShell in the project folder and try again."
} else {
    $current = git branch --show-current
    Write-Host ("Remote origin: " + (git remote get-url origin))
    Write-Host ("Current branch: " + $current)
    $dirty = git status --porcelain
    $busy  = @('.git/MERGE_HEAD', '.git/rebase-merge', '.git/rebase-apply', '.git/CHERRY_PICK_HEAD') | Where-Object { Test-Path $_ }
    if ($dirty) {
        Write-Warning "STOP. This folder has uncommitted or untracked changes:"
        $dirty
        Write-Host "Nothing was changed. This procedure will not commit, stash or discard them for you."
        Write-Host "Deal with them yourself (for example, commit them on their own branch), then start again at step 0a."
    } elseif ($busy) {
        Write-Warning ("STOP. A merge, rebase or cherry-pick is in progress (" + ($busy -join ", ") + "). Finish or abort it yourself, then start again at step 0a.")
    } elseif (-not $current) {
        Write-Warning "STOP. HEAD is detached (you are not on a branch). Switch to a branch yourself, then start again at step 0a."
    } else {
        $preflight = $true
        Write-Host "Working tree clean. Safe to continue to step 0b."
    }
}
```

**0b. Fetch and update `main` safely.** `git fetch` only downloads. `git switch main` runs only after the pre-flight passed. The merge is fast-forward only: if it refuses, your local `main` has commits that are not on `origin/main`. Nothing is reset or deleted; stop and ask before continuing.

```powershell
$mainReady = $false
if (-not $preflight) {
    Write-Warning "Step 0a did not pass in this window. Do not continue."
} else {
    git fetch origin
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "git fetch failed. Check your network and GitHub login, then start again at step 0a."
    } else {
        git switch main
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Could not switch to main. Nothing was changed."
        } else {
            git merge --ff-only origin/main
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "STOP. Your local main cannot be fast-forwarded to origin/main. Nothing was reset or discarded. Ask before continuing."
            } else {
                $localSha  = git rev-parse main
                $remoteSha = git rev-parse origin/main
                if ($localSha -eq $remoteSha) {
                    $mainReady = $true
                    Write-Host ("main is up to date at " + $localSha)
                } else {
                    Write-Warning "main and origin/main differ after the update. Do not continue."
                }
            }
        }
    }
}
```

**0c. Create the PR1 branch from the updated `main`.** The branch is not assumed to exist. If it already exists, locally or on `origin`, this block changes nothing and tells you; choose a different name (edit the `$branch` line) or inspect that branch first.

```powershell
$branch = "phase2/pr1-plan-and-baseline"
if (-not $mainReady) {
    Write-Warning "Step 0b did not complete in this window. Do not continue."
} else {
    $localBranch  = git branch --list $branch
    $remoteBranch = git ls-remote --heads origin $branch
    if ($localBranch -or $remoteBranch) {
        Write-Warning ("Branch '" + $branch + "' already exists (locally or on origin). Nothing was changed. Choose another name, or inspect that branch first.")
    } else {
        git switch --no-track -c $branch origin/main
        Write-Host ("Now on branch: " + (git branch --show-current))
    }
}
```

### Step 1: the commit SHA

It uses `origin/main`, so the answer is the same before and after you add the PR1 commit.

```powershell
git rev-parse origin/main
git log -1 --format="%H%n%an%n%ad%n%s" origin/main
```

### Step 2: CI on that exact commit

Needs the GitHub CLI (`gh auth login`); otherwise read the Actions page for that SHA. Expected: the tests workflow with `conclusion: success`, and all three jobs (Python 3.11, Python 3.12, browser) green in the run's page. The quotes around the field list matter: without them PowerShell splits it at the commas.

```powershell
$sha = git rev-parse origin/main
gh run list --branch main --commit $sha --json "workflowName,status,conclusion,headSha,url" --limit 5
```

### Step 3: the golden-facts check and the results fingerprint

The fingerprint uses canonical text (GMT timestamp, flags, `repr` of the score, status), so it does not depend on the pandas version.

**3a. Find Python.** Use the same window for 3b and step 4. If `python` opens the Microsoft Store instead of Python, install Python or use the `py` launcher; this block prefers `python` and falls back to `py`.

```powershell
$py = $null
$pyArgs0 = @()
if (Get-Command python -ErrorAction SilentlyContinue) {
    $py = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $py = "py"
    $pyArgs0 = @("-3")
}
if ($py) { Write-Host ("Using: " + $py + " " + ($pyArgs0 -join " ")) } else { Write-Warning "Python was not found on PATH." }
```

**3b. Run the check.** The script is a single-quoted here-string piped to Python; the closing `'@` must start its line. It reads `data/meteorwatch_full_review_report.csv`, so run it from the repository root.

```powershell
if (-not $py) {
    Write-Warning "Run step 3a first."
} else {
@'
from pathlib import Path
import hashlib
import pandas as pd
from meteorwatch.data import load_report

df = load_report(Path("data/meteorwatch_full_review_report.csv").read_bytes())
got = (len(df), int(df.ml_assessed.eq(True).sum()), int(df.baseline_flag.eq(True).sum()), int(df.iforest_flag.eq(True).sum()))
print("records, assessed, baseline flags, forest flags:", got, "->", "PASS" if got == (1074, 360, 44, 18) else "FAIL")

def canonical(frame):
    rows = []
    for ts, b, f, s, st in zip(frame.date, frame.baseline_flag, frame.iforest_flag, frame.iforest_score, frame.review_status):
        rows.append("|".join([
            ts.strftime("%Y-%m-%d %H:%M:%S"),
            "" if pd.isna(b) else str(bool(b)),
            "" if pd.isna(f) else str(bool(f)),
            "" if pd.isna(s) else repr(float(s)),
            st,
        ]))
    return "\n".join(rows).encode("utf-8")

print("fingerprint:", hashlib.sha256(canonical(df.sort_values("date"))).hexdigest())
print("duplicate GMT timestamps:", int(df.date.duplicated().sum()), "| first/last GMT:", df.date.min(), "/", df.date.max())
'@ | & $py @pyArgs0 -
}
```

### Step 4: dependencies and project files

```powershell
if (-not $py) {
    Write-Warning "Run step 3a first."
} else {
    & $py @pyArgs0 --version
    & $py @pyArgs0 -m pip list --format=freeze | Select-String -Pattern '^(streamlit|pandas|numpy|plotly|requests|google-genai|xlsxwriter|openpyxl|playwright|scikit-learn)=='
    Get-Content requirements.txt, requirements-dev.txt

    $hits = Select-String -Path requirements.txt, requirements-dev.txt -Pattern 'scikit'
    if ($hits) { $hits } else { Write-Host "scikit-learn: not listed in either requirements file (expected)." }

    foreach ($d in 'data', 'docs', 'meteorwatch', 'meteorwatch/ui', 'tests', '.github/workflows') {
        "--- $d"
        Get-ChildItem $d -Name
    }
}
```

### Step 5: after the two files are committed on the PR1 branch, confirm the protected files were not touched

It compares against the point where your branch left `main` (`origin/main...HEAD`, three dots), so commits other people add to `main` meanwhile cannot trigger a false alarm.

```powershell
git status --porcelain                      # expect no output: nothing uncommitted
git diff --name-status origin/main...HEAD   # expect exactly two lines, both "A": docs/PHASE2_PLAN.md and docs/PHASE2_BASELINE.md

git diff --quiet origin/main...HEAD -- app.py requirements.txt requirements-dev.txt CHANGELOG.md README.md .gitignore
if ($LASTEXITCODE -eq 0) {
    Write-Host "protected files untouched"
} else {
    Write-Warning "A PROTECTED FILE DIFFERS from the branch point. Do not merge."
}
```

## 4. Fill in once recorded

| Item | Recorded value | Recorded by, date (GMT) |
|---|---|---|
| Latest commit SHA | `4fb644ba11d580573f5b69128f75ed6b24ede7c7` | Verified 2026-11-21 (origin/main and branch point) |
| CI conclusion for that SHA | `success` (run #18; Python 3.11, Python 3.12 and browser jobs all passed) | Verified 2026-11-21 |
| Golden facts on `main` | PASS: 1,074 records; 360 assessed; 44 baseline flags; 18 forest flags | Verified 2026-11-21 |
| Results fingerprint on `main` matches `092b484a19ab6109ef458020443dfe84d16c8642b545328f36293926d7c1bc9c` | yes | Verified 2026-11-21 (canonical row lists identical to reviewed build). |
| Python version used for the check | Python 3.14.6 in repository `.venv` (pandas 3.1.1; NumPy 2.5.5) | Verified 2026-11-21 |
| Any difference found between `main` and the reviewed build | None in the CSV: Git blob SHA `d11677887c6657f8091b7b16a5e96bbfa752b446` matches; canonical rows identical | Verified 2026-11-21 |

## 5. Protected-file boundary

PR1 adds two documentation files and modifies nothing. These files are not changed by it, and not by any Phase 2 pull request without separate approval: `app.py`, `requirements.txt`, `requirements-dev.txt`, `CHANGELOG.md`, `README.md`, `.gitignore`. The one planned exception is a single line in `requirements-dev.txt` in PR3, which is proposed in advance (see the plan, section 8).
