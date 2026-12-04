$ErrorActionPreference = "Stop"

# KANTINFT LAMBDA DEPLOYMENT PACKAGING
$ProjectRoot = Split-Path -Parent $PSScriptRoot

$SourceDir = Join-Path $ProjectRoot "src"
$RequirementsFile = Join-Path $ProjectRoot "requirements.txt"

$BuildDir = Join-Path $ProjectRoot "build"
$PackageDir = Join-Path $BuildDir "lambda"

$DistDir = Join-Path $ProjectRoot "dist"
$ZipFile = Join-Path $DistDir "kantinft-lambda.zip"

Write-Host ""
Write-Host " KantinFT Lambda Deployment Packaging" -ForegroundColor Cyan

# 1. Validate prerequisites
Write-Host "[1/7] Checking prerequisites..." -ForegroundColor Yellow

if (-not (Test-Path $SourceDir)) {
    throw "Source directory not found."
}

if (-not (Test-Path $RequirementsFile)) {
    throw "requirements.txt not found."
}

$RequiredFiles = @(
    "__init__.py",
    "database.py",
    "validators.py",
    "order_service.py",
    "lambda_function.py",
    "logger.py"
)

foreach ($File in $RequiredFiles) {
    if (-not (Test-Path (Join-Path $SourceDir $File))) {
        throw "Required source file missing: $File"
    }
}

$PythonVersion = python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"

if ($LASTEXITCODE -ne 0) {
    throw "Python is not available."
}

if ($PythonVersion -ne "3.13") {
    throw "Python 3.13 is required."
}

Write-Host "Prerequisites validated." -ForegroundColor Green

# 2. Prepare clean build directories
Write-Host "[2/7] Preparing build directories..." -ForegroundColor Yellow

if (Test-Path $PackageDir) {
    Remove-Item $PackageDir -Recurse -Force
}

if (Test-Path $ZipFile) {
    Remove-Item $ZipFile -Force
}

New-Item -ItemType Directory -Force -Path $PackageDir | Out-Null
New-Item -ItemType Directory -Force -Path $DistDir | Out-Null

# 3. Install runtime dependencies
Write-Host "[3/7] Installing Lambda-compatible dependencies..." -ForegroundColor Yellow

python -m pip install `
    --requirement $RequirementsFile `
    --target $PackageDir `
    --platform manylinux2014_x86_64 `
    --implementation cp `
    --python-version 3.13 `
    --only-binary=:all: `
    --no-compile `
    --disable-pip-version-check

if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed."
}

Write-Host "Runtime dependencies installed." -ForegroundColor Green

# 4. Copy application source code
Write-Host "[4/7] Copying application source..." -ForegroundColor Yellow

$TargetSourceDir = Join-Path $PackageDir "src"

New-Item -ItemType Directory -Force -Path $TargetSourceDir | Out-Null

foreach ($File in $RequiredFiles) {
    Copy-Item `
        (Join-Path $SourceDir $File) `
        (Join-Path $TargetSourceDir $File)
}

# 5. Remove unnecessary Python cache
Write-Host "[5/7] Cleaning deployment package..." -ForegroundColor Yellow

Get-ChildItem `
    -Path $PackageDir `
    -Directory `
    -Recurse `
    -Filter "__pycache__" |
    Remove-Item -Recurse -Force

Get-ChildItem `
    -Path $PackageDir `
    -File `
    -Recurse `
    -Include "*.pyc", "*.pyo" |
    Remove-Item -Force

# 6. Create deployment ZIP
Write-Host "[6/7] Creating deployment ZIP..." -ForegroundColor Yellow

python -c "import shutil, sys; shutil.make_archive(sys.argv[1], 'zip', sys.argv[2])" `
    (Join-Path $DistDir "kantinft-lambda") `
    $PackageDir

if ($LASTEXITCODE -ne 0) {
    throw "ZIP creation failed."
}

# 7. Validate deployment artifact
Write-Host "[7/7] Validating deployment artifact..." -ForegroundColor Yellow

if (-not (Test-Path $ZipFile)) {
    throw "Deployment ZIP was not created."
}

$ZipSize = (Get-Item $ZipFile).Length
$ZipSizeMB = [math]::Round($ZipSize / 1MB, 2)

if ($ZipSize -gt 50MB) {
    throw "ZIP exceeds the direct upload size limit."
}

$UncompressedSize = (
    Get-ChildItem $PackageDir -File -Recurse |
    Measure-Object -Property Length -Sum
).Sum

if ($UncompressedSize -gt 250MB) {
    throw "Uncompressed package exceeds Lambda size limit."
}

$Checksum = (Get-FileHash $ZipFile -Algorithm SHA256).Hash

Write-Host ""
Write-Host " BUILD SUCCESSFUL" -ForegroundColor Green

Write-Host "Artifact : $ZipFile"
Write-Host "ZIP size : $ZipSizeMB MB"
Write-Host "Runtime  : Python 3.13"
Write-Host "Platform : Linux x86_64"
Write-Host "Handler  : src.lambda_function.lambda_handler"
Write-Host "SHA256   : $Checksum"

Write-Host ""
Write-Host "Deployment package is ready." -ForegroundColor Green