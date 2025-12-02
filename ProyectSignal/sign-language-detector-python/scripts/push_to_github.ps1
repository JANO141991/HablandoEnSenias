<#
PowerShell helper to add, commit and push a repo to GitHub.
Usage:
    .\push_to_github.ps1 -RepoUrl "https://github.com/yourname/yourrepo.git" -CommitMessage "Initial commit" -CreateRemote

Flags:
    -RepoUrl - (optional) If provided, sets or updates origin remote to this URL.
    -CommitMessage - (optional) Commit message. Defaults to "chore: initial commit".
    -CreateRemote - (switch) If provided and `gh` CLI exists, create a remote GitHub repo and set it as origin.

Note: This script assumes you run it from the repository root.
#>
param(
    [string]$RepoUrl,
    [string]$CommitMessage = "chore: initial commit",
    [switch]$CreateRemote
)

function CheckCommand($cmd) {
    $errorActionPreference = 'SilentlyContinue'
    $res = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($null -eq $res) { return $false }
    return $true
}

$cwd = Get-Location
Write-Host "Working directory: $cwd"

if (-not (CheckCommand "git")) {
    Write-Host "git no está instalado en este entorno. Instálalo y vuelve a ejecutar este script." -ForegroundColor Red
    exit 1
}

# If requested and gh exists, create the remote repo via gh
if ($CreateRemote) {
    if (-not (CheckCommand "gh")) {
        Write-Host "Flag -CreateRemote especificado pero no se encontró la CLI 'gh'. Installa la GitHub CLI o crea el repo manualmente." -ForegroundColor Yellow
    } else {
        $repoName = Split-Path -Leaf $cwd
        Write-Host "Creando repo en GitHub usando gh..."
        gh auth status 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Autenticando con GitHub CLI (gh auth login)..." -ForegroundColor Cyan
            gh auth login
        }
        gh repo create $repoName --public --source . --remote origin --push --confirm
        if ($LASTEXITCODE -ne 0) {
            Write-Host "gh repo create falló. Revisa los errores anteriores." -ForegroundColor Red
        } else {
            Write-Host "Repo creado y configurado como 'origin' y push hecho." -ForegroundColor Green
            exit 0
        }
    }
}

# Stage changes and commit
Write-Host "Agregando archivos al área de staging..."
git add .

Write-Host "Creando commit..."
$st = git status --porcelain 2>$null
if ($st -ne "") {
    git commit -m "$CommitMessage"
} else {
    Write-Host "No hay cambios para commitear." -ForegroundColor Yellow
}

# Set remote if provided
if ($RepoUrl) {
    # If origin exists, set-url, otherwise add remote
    $remotes = git remote
    if ($remotes -match "origin") {
        Write-Host "Actualizando URL de 'origin'..."
        git remote set-url origin $RepoUrl
    } else {
        Write-Host "Agregando remote 'origin'..."
        git remote add origin $RepoUrl
    }
}

# Push to origin
Write-Host "Pusheando a remote 'origin' (branch actual) ..."
$branch = git branch --show-current
if (-not $branch) { $branch = "master" }

# Force push if remote exists and user accepted
$pushResult = git push -u origin $branch
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error empujando al repo. Revisa que tengas permisos para escribir y que la URL sea correcta." -ForegroundColor Red
}

Write-Host "Listo. Comprueba el repo remoto y que los cambios estén ahí." -ForegroundColor Green
