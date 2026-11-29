# redroid-phone

On-demand ARM64 Android 13 phone in GitHub Actions, for smoke-testing APKs —
especially ARM64 games, which crash on x86_64 emulators (Revyl, Emuly).

One run = one disposable phone: Redroid 13 (64-bit-only) ARM64 in Docker on a
GitHub-hosted `ubuntu-24.04-arm` runner (4 vCPU, 16 GB RAM, 14 GB SSD —
free on public repos). The run boots Android, installs your APK, launches
it, screenshots it, dumps logcat, and writes a verdict.

## Trigger a test

### From the web

1. Repo → **Actions** tab → **Redroid Phone — APK test** → **Run workflow**.
2. Paste the direct APK URL (`apk_url`), keep `wait_seconds` at 20, **Run workflow**.
3. When the run finishes, open it → **Artifacts** → download `redroid-test-<n>`.

### From the command line

```sh
./trigger.sh "https://example.com/app.apk"   # wait defaults to 20s
```

Needs `gh` authenticated once (`gh auth login`) with a token that has the
`repo` and `workflow` scopes.

## What you get back

| File | Contents |
| --- | --- |
| `verdict.txt` | First line is the verdict: `RUNNING`, `CRASHED`, `DOWNLOAD_FAILED`, or `INSTALL_FAILED` — then package, pid, and reason. |
| `screenshot.png` | Screen a few seconds after launch. |
| `logcat.txt` | Full logcat from boot (cleared) to verdict. |
| `install.log` | `adb install` output. |
| `launch.log` | `am start` launch output. |

A green run does **not** mean the app works — a crash is a test result,
not a workflow failure. Read `verdict.txt`.

## Rules and limits

- The APK URL must be a **direct public HTTPS link** (GitHub release,
  direct file host). Google Drive links do not work — they need login.
- The app needs a launcher activity (`am start` launches it; `monkey` does not work on Redroid).
- No Play Services, no GPU (software rendering), no sensors/SIM.
- Disk is 14 GB: the Redroid image is ~1 GB, so a very large APK plus the
  image must fit.
- One run tests one APK. Runs are independent; trigger as many as you like.

## Proven by live runs (2026-11-29)

- Binder works on the GitHub ARM runner (binderfs mount + `binder_linux`
  in lsmod). Ashmem is NOT available, so the workflow always falls back to
  `androidboot.use_memfd=true`.
- Redroid 11 was dropped: it kept dying on the new runner kernel without
  ashmem. The image is now `redroid/redroid:13.0.0_64only-latest`.
- Launch uses `am start` on the resolved launcher activity, not `monkey`:
  `monkey` silently failed to open the app (screenshot showed only the
  home screen), while `am start` actually launches it.

## Files

- `.github/workflows/redroid-phone.yml` — the workflow (self-contained, no checkout needed).
- `trigger.sh` — `gh api` workflow_dispatch trigger.
