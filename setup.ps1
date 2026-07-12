# setup.ps1
# Jalankan sekali di folder project (D:\project\gemini) untuk cek environment
# dan menyiapkan struktur folder yang dipakai split_triptych.py & prompt_builder.py
#
# Cara jalankan:
#   (venv) PS D:\project\gemini> .\setup.ps1
#
# Kalau kena error "execution of scripts is disabled", jalankan dulu:
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

Write-Host "=== Setup Gemini Triptych Pipeline ===" -ForegroundColor Cyan
Write-Host ""

# 1. Cek ffmpeg & ffprobe
$ffmpeg  = Get-Command ffmpeg  -ErrorAction SilentlyContinue
$ffprobe = Get-Command ffprobe -ErrorAction SilentlyContinue

if (-not $ffmpeg -or -not $ffprobe) {
    Write-Host "[WARNING] ffmpeg/ffprobe tidak ditemukan di PATH." -ForegroundColor Yellow
    Write-Host "  Download: https://www.gyan.dev/ffmpeg/builds/ (ambil 'ffmpeg-release-essentials.zip')"
    Write-Host "  Extract, lalu tambahkan folder '...\bin' ke PATH Windows,"
    Write-Host "  ATAU taruh ffmpeg.exe + ffprobe.exe langsung di folder ini (D:\project\gemini)."
} else {
    Write-Host "[OK] ffmpeg  : $($ffmpeg.Source)"  -ForegroundColor Green
    Write-Host "[OK] ffprobe : $($ffprobe.Source)" -ForegroundColor Green
}
Write-Host ""

# 2. Cek python (pastikan yang aktif adalah python di dalam venv)
$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) {
    Write-Host "[OK] python  : $($python.Source)" -ForegroundColor Green
    if ($python.Source -notlike "*venv*") {
        Write-Host "[WARNING] Python yang aktif sepertinya BUKAN dari venv." -ForegroundColor Yellow
        Write-Host "  Aktifkan venv dulu: .\venv\Scripts\Activate.ps1"
    }
} else {
    Write-Host "[ERROR] python tidak ditemukan di PATH" -ForegroundColor Red
}
Write-Host ""

# 3. Buat struktur folder yang dipakai pipeline
$folders = @(
    "raw_scenes",          # taruh triptych mentah (gambar/video) hasil Gemini di sini
    "output\panels",       # hasil split_triptych.py (left/center/right) masuk sini
    "output\video"         # hasil akhir video per panel dari Veo 3 (kalau dipakai)
)

foreach ($f in $folders) {
    if (-not (Test-Path $f)) {
        New-Item -ItemType Directory -Path $f -Force | Out-Null
        Write-Host "[created] $f"
    } else {
        Write-Host "[exists]  $f"
    }
}
Write-Host ""

# 4. Cek file inti pipeline ada semua
$requiredFiles = @("prompt.txt", "prompt_data.json", "prompt_builder.py", "split_triptych.py")
$missing = @()
foreach ($f in $requiredFiles) {
    if (Test-Path $f) {
        Write-Host "[OK] $f ada"
    } else {
        Write-Host "[MISSING] $f tidak ditemukan di folder ini" -ForegroundColor Red
        $missing += $f
    }
}
Write-Host ""

if ($missing.Count -gt 0) {
    Write-Host "Masih ada file yang belum ada, pastikan semua file dari package sudah di-extract ke folder ini." -ForegroundColor Yellow
} else {
    Write-Host "Semua file inti sudah lengkap." -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Langkah selanjutnya ===" -ForegroundColor Cyan
Write-Host "  1. Taruh hasil triptych (gambar/video) dari Gemini ke folder 'raw_scenes\'"
Write-Host "     (nama bebas, mis. scene_1.png, scene_2.mp4, dst)"
Write-Host "  2. Jalankan: python split_triptych.py raw_scenes --batch --outdir output\panels"
Write-Host "  3. Cek hasil 3 panel per scene di 'output\panels\'"
Write-Host "  4. Untuk ambil teks prompt gambar per scene:"
Write-Host "     python -c ""from prompt_builder import build_prompt_from_files; print(build_prompt_from_files('prompt.txt','prompt_data.json',scene='scene_1'))"""
Write-Host "  5. Untuk ambil motion_prompt satu panel (buat Veo 3 image-to-video):"
Write-Host "     python -c ""import json; from prompt_builder import build_video_prompt; d=json.load(open('prompt_data.json')); print(build_video_prompt(d,'scene_1','left'))"""
