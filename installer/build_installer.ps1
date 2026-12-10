<#
.SYNOPSIS
    Builds an Offline Portable Bundle + Windows Installer (.exe) for Darkwar Zombie Auto-Bot.
    Bundles: Portable Python 3.11 (with dependencies), MinGit 64-bit, Git repo (branch map/ss7),
    and native DarkwarBot.exe launcher.
#>
param(
    [string]$RepoUrl = "https://github.com/jirawatp058/bot-darkwar-survival.git",
    [string]$Branch = "map/ss7",
    [switch]$FromRemote,
    [switch]$CleanStage
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BuildDir = Join-Path $ProjectRoot "build"
$CacheDir = Join-Path $BuildDir "cache"
$StageDir = Join-Path $BuildDir "stage"
$DistDir = Join-Path $ProjectRoot "dist"

$RuntimeDir = Join-Path $StageDir "runtime"
$PythonDir = Join-Path $RuntimeDir "python"
$MinGitDir = Join-Path $RuntimeDir "mingit"
$AppDir = Join-Path $StageDir "app"

New-Item -ItemType Directory -Force -Path $CacheDir, $DistDir | Out-Null

function Write-Step([string]$Msg) {
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "[*] $Msg" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
}

function Get-GitHubReleaseAsset([string]$Repo, [string]$RegexPattern) {
    $headers = @{ "User-Agent" = "DarkwarBot-Installer-Builder" }
    $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/latest" -Headers $headers
    $page = 1
    while ($true) {
        $assetsUrl = "https://api.github.com/repos/$Repo/releases/$($release.id)/assets?per_page=100&page=$page"
        $assets = Invoke-RestMethod -Uri $assetsUrl -Headers $headers
        if (-not $assets -or $assets.Count -eq 0) {
            break
        }
        $match = $assets | Where-Object { $_.name -match $RegexPattern } | Select-Object -First 1
        if ($match) {
            return $match
        }
        if ($assets.Count -lt 100) {
            break
        }
        $page++
    }
    throw "Could not find release asset matching '$RegexPattern' in $Repo (tag: $($release.tag_name))"
}

function Download-Cached([string]$Url, [string]$FileName) {
    $dest = Join-Path $CacheDir $FileName
    if (Test-Path $dest) {
        Write-Host "[+] Using cached download: $FileName" -ForegroundColor Green
        return $dest
    }
    Write-Host "[*] Downloading $FileName ..." -ForegroundColor Yellow
    $ProgressPreference = "SilentlyContinue"
    Invoke-WebRequest -Uri $Url -OutFile $dest -UseBasicParsing
    Write-Host "[+] Saved to $dest" -ForegroundColor Green
    return $dest
}

# ---------------------------------------------------------
# 1. Clean & prepare staging folder
# ---------------------------------------------------------
if ($CleanStage -and (Test-Path $StageDir)) {
    Write-Step "Cleaning existing staging directory"
    Remove-Item -Recurse -Force $StageDir
}
New-Item -ItemType Directory -Force -Path $StageDir, $RuntimeDir | Out-Null

# ---------------------------------------------------------
# 2. Download & extract Portable Python 3.11 (python-build-standalone)
# ---------------------------------------------------------
Write-Step "Preparing Portable Python 3.11"
$pythonExe = Join-Path $PythonDir "python.exe"
if (-not (Test-Path $pythonExe)) {
    $pyAsset = Get-GitHubReleaseAsset `
        -Repo "astral-sh/python-build-standalone" `
        -RegexPattern "^cpython-3\.11\.\d+\+\d+-x86_64-pc-windows-msvc-install_only_stripped\.tar\.gz$"
    $pyArchive = Download-Cached -Url $pyAsset.browser_download_url -FileName $pyAsset.name

    $pyTempExtract = Join-Path $BuildDir "py_extract_tmp"
    if (Test-Path $pyTempExtract) { Remove-Item -Recurse -Force $pyTempExtract }
    New-Item -ItemType Directory -Force -Path $pyTempExtract | Out-Null

    Write-Host "[*] Extracting Portable Python..." -ForegroundColor Yellow
    & tar.exe -xzf $pyArchive -C $pyTempExtract
    if ($LASTEXITCODE -ne 0) { throw "Failed to extract Portable Python archive." }

    $extractedPython = Join-Path $pyTempExtract "python"
    if (-not (Test-Path (Join-Path $extractedPython "python.exe"))) {
        throw "Unexpected archive layout: python\python.exe not found."
    }
    if (Test-Path $PythonDir) { Remove-Item -Recurse -Force $PythonDir }
    Move-Item -Path $extractedPython -Destination $PythonDir
    Remove-Item -Recurse -Force $pyTempExtract
    Write-Host "[+] Portable Python ready at $PythonDir" -ForegroundColor Green
} else {
    Write-Host "[+] Portable Python already staged." -ForegroundColor Green
}

# ---------------------------------------------------------
# 3. Install Python dependencies into Portable Python
# ---------------------------------------------------------
Write-Step "Installing Python dependencies from requirements.txt"
$reqPath = Join-Path $ProjectRoot "requirements.txt"
if (-not (Test-Path $reqPath)) {
    throw "requirements.txt not found at $reqPath"
}
& $pythonExe -m pip install --upgrade pip --no-warn-script-location
if ($LASTEXITCODE -ne 0) { throw "Failed to upgrade pip." }

& $pythonExe -m pip install --no-cache-dir --no-warn-script-location -r $reqPath
if ($LASTEXITCODE -ne 0) { throw "Failed to install Python dependencies." }

# Verify imports & pythonw.exe inside Portable Python
Write-Host "[*] Verifying Portable Python runtime..." -ForegroundColor Yellow
$pythonwExe = Join-Path $PythonDir "pythonw.exe"
if (-not (Test-Path $pythonwExe)) { throw "pythonw.exe not found in Portable Python." }
& $pythonExe -c "import pyautogui, cv2, PIL, pywinauto, numpy, tkinter, rapidocr_onnxruntime; print('ALL IMPORTS OK')"
if ($LASTEXITCODE -ne 0) { throw "Import verification failed in Portable Python." }

# ---------------------------------------------------------
# 4. Download & extract Portable MinGit (64-bit)
# ---------------------------------------------------------
Write-Step "Preparing Portable MinGit (64-bit)"
$gitExe = Join-Path $MinGitDir "cmd\git.exe"
if (-not (Test-Path $gitExe)) {
    $gitAsset = Get-GitHubReleaseAsset `
        -Repo "git-for-windows/git" `
        -RegexPattern "^MinGit-[\d\.]+-64-bit\.zip$"
    $gitArchive = Download-Cached -Url $gitAsset.browser_download_url -FileName $gitAsset.name

    if (Test-Path $MinGitDir) { Remove-Item -Recurse -Force $MinGitDir }
    New-Item -ItemType Directory -Force -Path $MinGitDir | Out-Null

    Write-Host "[*] Extracting MinGit..." -ForegroundColor Yellow
    & tar.exe -xf $gitArchive -C $MinGitDir
    if ($LASTEXITCODE -ne 0) { throw "Failed to extract MinGit archive." }

    if (-not (Test-Path $gitExe)) {
        throw "MinGit extraction failed: cmd\git.exe not found."
    }
    Write-Host "[+] Portable MinGit ready at $MinGitDir" -ForegroundColor Green
} else {
    Write-Host "[+] Portable MinGit already staged." -ForegroundColor Green
}

& $gitExe --version

# ---------------------------------------------------------
# 5. Stage Git repository (branch: map/ss7)
# ---------------------------------------------------------
Write-Step "Staging Git repository (branch: $Branch)"
if (Test-Path $AppDir) {
    Remove-Item -Recurse -Force $AppDir
}

if ($FromRemote) {
    Write-Host "[*] Cloning directly from remote $RepoUrl ($Branch)..." -ForegroundColor Yellow
    & $gitExe clone --branch $Branch --single-branch $RepoUrl $AppDir
    if ($LASTEXITCODE -ne 0) { throw "git clone from remote failed." }
} else {
    Write-Host "[*] Cloning from local workspace ($Branch) and setting remote to $RepoUrl..." -ForegroundColor Yellow
    & $gitExe clone --branch $Branch --single-branch --no-hardlinks $ProjectRoot $AppDir
    if ($LASTEXITCODE -ne 0) { throw "git clone from local workspace failed." }

    & $gitExe -C $AppDir remote set-url origin $RepoUrl
    if ($LASTEXITCODE -ne 0) { throw "Failed to set origin remote URL." }

    # Copy launcher.py & requirements.txt if not yet committed in local repo
    $warnUncommitted = $false
    foreach ($f in @("launcher.py", "requirements.txt")) {
        $targetFile = Join-Path $AppDir $f
        if (-not (Test-Path $targetFile)) {
            Copy-Item -Path (Join-Path $ProjectRoot $f) -Destination $targetFile -Force
            $warnUncommitted = $true
        }
    }
    if ($warnUncommitted) {
        Write-Host "[!] WARNING: launcher.py / requirements.txt were not committed yet and were copied manually." -ForegroundColor Yellow
        Write-Host "    Before distributing to users, commit & push them to branch '$Branch' and rebuild with -FromRemote." -ForegroundColor Yellow
    }
}

# Remove Hidden attribute on .git so Inno Setup always packages the Git repository
$stagedGitDir = Join-Path $AppDir ".git"
if (Test-Path $stagedGitDir) {
    $gitItem = Get-Item -Force $stagedGitDir
    $gitItem.Attributes = $gitItem.Attributes -band (-bnot [System.IO.FileAttributes]::Hidden)
}

# Remove __pycache__ inside staged app if any
Get-ChildItem -Path $AppDir -Filter "__pycache__" -Directory -Recurse -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

# ---------------------------------------------------------
# 6. Compile native DarkwarBot.exe launcher stub
# ---------------------------------------------------------
Write-Step "Compiling DarkwarBot.exe launcher stub"
$cscPath = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $cscPath)) {
    throw "C# compiler not found at $cscPath"
}
$stubCs = Join-Path $ScriptDir "LauncherStub.cs"
$launcherExe = Join-Path $StageDir "DarkwarBot.exe"
$iconPath = Join-Path $ProjectRoot "images\app.ico"

$cscArgs = @("/nologo", "/codepage:65001", "/target:winexe", "/optimize+", "/out:$launcherExe", "/reference:System.Windows.Forms.dll")
if (Test-Path $iconPath) {
    $cscArgs += "/win32icon:$iconPath"
    Write-Host "[+] Embedding icon: $iconPath" -ForegroundColor Green
}
$cscArgs += $stubCs

& $cscPath @cscArgs
if ($LASTEXITCODE -ne 0) { throw "Failed to compile DarkwarBot.exe" }
Write-Host "[+] Built $launcherExe" -ForegroundColor Green

# ---------------------------------------------------------
# 7. Build Inno Setup Installer (.exe)
# ---------------------------------------------------------
Write-Step "Building Windows Installer (DarkwarBot-Setup.exe)"
$isccCandidates = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
)
$isccExe = $null
$cmdIscc = Get-Command iscc -ErrorAction SilentlyContinue
if ($cmdIscc) {
    $isccExe = $cmdIscc.Source
} else {
    foreach ($c in $isccCandidates) {
        if (Test-Path $c) {
            $isccExe = $c
            break
        }
    }
}

if ($isccExe) {
    $issFile = Join-Path $ScriptDir "DarkwarBot.iss"
    & $isccExe $issFile
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup build failed." }
    $setupExe = Join-Path $DistDir "DarkwarBot-Setup.exe"
    $sizeMB = [math]::Round((Get-Item $setupExe).Length / 1MB, 1)
    Write-Host "`n[SUCCESS] Installer built: $setupExe ($sizeMB MB)" -ForegroundColor Green
} else {
    Write-Host "[!] Inno Setup 6 (ISCC.exe) was not found on this PC." -ForegroundColor Yellow
    Write-Host "    The portable bundle is ready in: $StageDir" -ForegroundColor Yellow
    Write-Host "    To compile dist\DarkwarBot-Setup.exe, install Inno Setup 6:" -ForegroundColor Yellow
    Write-Host "      winget install JRSoftware.InnoSetup" -ForegroundColor White
    Write-Host "    Then re-run: powershell -ExecutionPolicy Bypass -File .\installer\build_installer.ps1" -ForegroundColor White
}
