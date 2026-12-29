# Install or update the ui-demo-video skill into ~/.claude/skills/ui-demo-video. Safe to run again.
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
$skills = if ($env:CLAUDE_SKILLS_DIR) { $env:CLAUDE_SKILLS_DIR } else { Join-Path $HOME '.claude/skills' }
$dst = Join-Path $skills 'ui-demo-video'
$py = Get-Command python -ErrorAction SilentlyContinue  # works on Windows PowerShell 5.1 and pwsh 7
if (-not $py) { $py = Get-Command py }
$py = $py.Source

New-Item -ItemType Directory -Force $dst | Out-Null
foreach ($item in 'SKILL.md', 'scripts', 'references', 'assets') {
    $target = Join-Path $dst $item
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    Copy-Item -Recurse (Join-Path $src $item) $target
}
Get-ChildItem $dst -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Write-Host "Copied skill to $dst"

& $py -m pip install --quiet --upgrade playwright imageio-ffmpeg pillow
if ($LASTEXITCODE) { throw 'pip install failed' }
& $py -m playwright install chromium
if ($LASTEXITCODE) { throw 'playwright install failed' }

Write-Host @"

Done. Next steps:
  1. Set a voice key (OpenRouter is the default provider), then restart the terminal:
       setx OPENROUTER_API_KEY <key>
     Optional: ELEVENLABS_API_KEY, DEEPGRAM_API_KEY, OPENAI_API_KEY
  2. Restart Claude Code, then ask: "make a demo video of <your app or URL>"
  3. Or try the example without any key:
       python "$src\scripts\selftest.py"
"@
