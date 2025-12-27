# Script PowerShell pour nettoyer et recréer le venv
# Usage: .\QUICK_FIX_VENV.ps1

Write-Host "🧹 Nettoyage de l'environnement virtuel..." -ForegroundColor Yellow

# Arrêter tous les processus Python
Write-Host "`n1️⃣  Arrêt des processus Python..." -ForegroundColor Cyan
$pythonProcesses = Get-Process python* -ErrorAction SilentlyContinue
if ($pythonProcesses) {
    Write-Host "   Processus trouvés, arrêt en cours..."
    $pythonProcesses | Stop-Process -Force
    Start-Sleep -Seconds 2
} else {
    Write-Host "   Aucun processus Python en cours"
}

# Essayer de supprimer venv
Write-Host "`n2️⃣  Suppression de venv..." -ForegroundColor Cyan
if (Test-Path venv) {
    try {
        Remove-Item -Recurse -Force venv -ErrorAction Stop
        Write-Host "   ✅ venv supprimé avec succès" -ForegroundColor Green
    } catch {
        Write-Host "   ⚠️  Impossible de supprimer venv (fichiers verrouillés)" -ForegroundColor Yellow
        Write-Host "   💡 Création d'un nouveau venv avec nom différent..." -ForegroundColor Yellow
        $useNewName = $true
    }
} else {
    Write-Host "   ℹ️  venv n'existe pas" -ForegroundColor Gray
    $useNewName = $false
}

# Vérifier Python 3.11
Write-Host "`n3️⃣  Vérification Python 3.11..." -ForegroundColor Cyan
try {
    $pythonVersion = py -3.11 --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ Python 3.11 trouvé: $pythonVersion" -ForegroundColor Green
        $pythonCmd = "py -3.11"
    } else {
        throw "py -3.11 non disponible"
    }
} catch {
    Write-Host "   ❌ Python 3.11 non trouvé" -ForegroundColor Red
    Write-Host "   💡 Installez Python 3.11 depuis https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# Créer nouveau venv
Write-Host "`n4️⃣  Création du nouvel environnement virtuel..." -ForegroundColor Cyan
if ($useNewName) {
    $venvName = "venv311"
    Write-Host "   Création de $venvName (ancien venv non supprimé)" -ForegroundColor Yellow
} else {
    $venvName = "venv"
}

& $pythonCmd -m venv $venvName
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ $venvName créé avec succès" -ForegroundColor Green
} else {
    Write-Host "   ❌ Erreur lors de la création" -ForegroundColor Red
    exit 1
}

# Activer et installer dépendances
Write-Host "`n5️⃣  Installation des dépendances..." -ForegroundColor Cyan
& ".\$venvName\Scripts\Activate.ps1"
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Sanity check
Write-Host "`n6️⃣  Vérification MediaPipe..." -ForegroundColor Cyan
python test_mediapipe_sanity.py

Write-Host "`n✅ Configuration terminée !" -ForegroundColor Green
if ($useNewName) {
    Write-Host ""
    Write-Host "⚠️  NOTE: Utilisez '$venvName' au lieu de 'venv'" -ForegroundColor Yellow
    Write-Host "   Activer avec: .\$venvName\Scripts\Activate.ps1" -ForegroundColor Yellow
}

