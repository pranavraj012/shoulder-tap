# Run on a throwaway machine only: it ends by uninstalling.
if (-not $env:CI) { throw "This removes your settings. It's meant for GitHub's test machines." }
$ErrorActionPreference = "Stop"
$env:PATH = "$(uv tool dir --bin);$env:PATH"
$home_ = "$env:LOCALAPPDATA\shoulder-tap"
$python = "$(uv tool dir)\shoulder-tap\Scripts\python.exe"
function Check($ok, $what) { if ($ok) { "ok: $what" } else { Get-Content "$home_\watcher.log" -ErrorAction SilentlyContinue; throw "FAILED: $what" } }

tap | Out-String | Tee-Object -Variable text; Check ($text -match "tap setup") "says to run setup first"
tap setup --defaults; Check ($LASTEXITCODE -eq 0) "setup downloads the voices"
& $python -c "from shoulder_tap import speech; clip = speech.synthesize('Boss, Claude needs you.'); print(len(clip)); assert len(clip) > 40000"
Check ($LASTEXITCODE -eq 0) "it can speak"
tap start; Check ($LASTEXITCODE -eq 0) "it starts"
foreach ($i in 1..60) { if (Select-String "voice loaded" "$home_\watcher.log" -Quiet) { break }; Start-Sleep 1 }
tap send "Hello from a new PC"; Start-Sleep 8
Check (Select-String "speaking as af_heart" "$home_\watcher.log" -Quiet) "a message reaches the voice"
& $python -c "from shoulder_tap import hooks; [hooks.set_enabled(n, True) for n in hooks.HOOKS]"
$saved = Get-Content "$HOME\.claude\settings.json" -Raw | ConvertFrom-Json
Check ($saved.hooks.Stop -and $saved.hooks.Notification -and $saved.hooks.SessionStart) "hooks are added"
tap | Out-String; tap doctor
tap stop; Check ($LASTEXITCODE -eq 0) "it stops"
tap uninstall --yes
Check (-not (Test-Path $home_)) "uninstall removes everything"
Check ((Get-Content "$HOME\.claude\settings.json" -Raw).Trim() -eq "{}") "and its hooks"
exit 0
