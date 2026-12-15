# rea-video Studio — Windows build (Windows 10/11 x64, PowerShell 5.1+ or pwsh)
# Outputs:
#   dist\rea-video-studio.exe          portable, single file, no install
#   dist\rea-video-studio-setup.exe    installer (only if Inno Setup 6 is present)
# Steps run in order; any failure stops the build with the step name.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Step($name, [scriptblock]$body) {
    Write-Host "`n==> $name" -ForegroundColor Cyan
    & $body
    if ($LASTEXITCODE -ne 0) { throw "FAILED at step: $name (exit $LASTEXITCODE)" }
}

Step "1. Create build venv" { py -3.11 -m venv .venv-build }
$py = ".\.venv-build\Scripts\python.exe"
Step "2. Install build dependencies" {
    & $py -m pip install --upgrade pip
    & $py -m pip install -r requirements.txt pyinstaller pytest
}

Step "3. Run unit tests" {
    $env:QT_QPA_PLATFORM = "offscreen"
    $env:PYTHONPATH = "src"
    & $py -m pytest -q tests -m "not integration and not windows"
}

# Excluded: every Qt WebEngine module, so no embedded Chromium/Edge engine.
$exclude = @(
  "--exclude-module", "PySide6.QtWebEngineCore",
  "--exclude-module", "PySide6.QtWebEngineWidgets",
  "--exclude-module", "PySide6.QtWebEngineQuick",
  "--exclude-module", "PySide6.QtWebChannel",
  "--exclude-module", "PySide6.QtWebView"
)
# Bundle the VC runtime DLLs explicitly so the exe needs no separately
# installed Visual C++ Redistributable on a clean PC.
$vcDlls = @()
foreach ($name in @("vcruntime140.dll", "vcruntime140_1.dll",
                    "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll")) {
    foreach ($dir in @("$env:SystemRoot\System32",
                       (Split-Path (Get-Command python -ErrorAction SilentlyContinue).Source -ErrorAction SilentlyContinue))) {
        if ($dir -and (Test-Path "$dir\$name")) {
            $vcDlls += @("--add-binary", "$dir\$name;.")
            break
        }
    }
}
Write-Host "VC runtime DLLs bundled: $($vcDlls.Count / 2)"
$common = @(
  "--noconfirm", "--clean", "--windowed",
  "--name", "rea-video-studio",
  "--icon", "$PWD\src\assets\app.ico",
  "--add-data", "$PWD\src\assets;assets",
  "--paths", "$PWD\src",
  "--collect-submodules", "rea_video",
  # Data files the engine reads at runtime (found missing by the GUI
  # verification run: capabilities/routing.yaml, rapidocr config.yaml)
  "--collect-data", "rea_video",
  "--collect-data", "rapidocr_onnxruntime",
  "--collect-data", "rapidocr"
) + $exclude + $vcDlls

# 4. Onedir build first: a plain folder we can inspect file by file.
Step "4. PyInstaller onedir (for inspection)" {
    & $py -m PyInstaller @common --onedir --distpath build\onedir --workpath build\work --specpath build src\app\main.py
}

Step "5. Verify no WebView2 / WebEngine files in bundle" {
    $root = "build\onedir\rea-video-studio"
    $bad = @()
    $bad += Get-ChildItem $root -Recurse -File | Where-Object {
        $_.Name -match "WebView2|msedgewebview|QtWebEngine|Qt6WebEngine|Qt6WebView|QtWebChannel"
    }
    # Binaries are not compressed, so a string scan is meaningful for them.
    $bad += Get-ChildItem $root -Recurse -Include *.dll,*.pyd,*.exe -File |
        Select-String -Pattern "WebView2Loader|msedgewebview2" -SimpleMatch -List |
        ForEach-Object { $_.Path }
    if ($bad.Count -gt 0) {
        $bad | ForEach-Object { Write-Host "  WebView2/WebEngine reference: $_" -ForegroundColor Red }
        throw "WebView2 or WebEngine content found in bundle"
    }
    Write-Host "  OK: no WebView2 or WebEngine files in $root"
    $qwindows = Get-ChildItem $root -Recurse -Filter qwindows.dll -File
    if (-not $qwindows) { throw "Qt platform plugin qwindows.dll missing from bundle" }
    Write-Host "  OK: Qt platform plugin present: $($qwindows[0].FullName)"
    $vc = Get-ChildItem $root -Recurse -Include vcruntime140*.dll,msvcp140*.dll -File
    if (-not $vc) { throw "VC runtime DLLs missing from bundle" }
    $vc | ForEach-Object { Write-Host "  VC runtime: $($_.Name)" }
}

# 6. Portable single-file exe.
Step "6. PyInstaller onefile (portable exe)" {
    & $py -m PyInstaller @common --onefile --distpath dist --workpath build\work --specpath build src\app\main.py
}

Step "7. Self-test the packaged exe" {
    # --windowed exe: no console, so verify exit code + marker file.
    Remove-Item dist\selftest-ok.txt -ErrorAction SilentlyContinue
    $proc = Start-Process .\dist\rea-video-studio.exe -ArgumentList "--selftest" -Wait -PassThru
    $marker = Get-Content dist\selftest-ok.txt -ErrorAction SilentlyContinue
    Write-Host "  exit=$($proc.ExitCode) marker=$marker"
    if ($proc.ExitCode -ne 0 -or ($marker -notmatch "selftest ok")) { throw "self-test failed" }
}

Step "7b. Engine entry point in packaged exe" {
    $proc = Start-Process .\dist\rea-video-studio.exe -ArgumentList "--engine","--help" -Wait -PassThru -RedirectStandardOutput dist\engine-help.txt -RedirectStandardError dist\engine-help-err.txt
    Get-Content dist\engine-help.txt -ErrorAction SilentlyContinue | Select-Object -First 5
    if ($proc.ExitCode -ne 0) { throw "--engine --help failed (exit $($proc.ExitCode))" }
    if (-not (Select-String -Path dist\engine-help.txt -Pattern "decompose" -Quiet)) {
        throw "--engine --help output missing 'decompose'"
    }
    Write-Host "  OK: --engine entry point works in frozen exe"
}

Step "8. Write SHA-256 checksum" {
    $hash = Get-FileHash dist\rea-video-studio.exe -Algorithm SHA256
    "$($hash.Hash.ToLower())  rea-video-studio.exe" | Set-Content dist\SHA256SUMS.txt
    Write-Host "  $($hash.Hash)"
}

# 9. Installer (optional).
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (Test-Path $iscc) {
    Step "9. Build installer" { & $iscc installer\rea-video-studio.iss }
} else {
    Write-Host "`nInno Setup not found: installer skipped (portable exe is complete)." -ForegroundColor Yellow
}

Write-Host "`nDONE: dist\rea-video-studio.exe" -ForegroundColor Green
