@echo off
setlocal
cd /d "%~dp0"

echo ========================================================
echo   Familiada LED - Build File .EXE (Windows Standalone)
echo ========================================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python tidak ditemukan di PATH.
    echo Unduh Python dari https://www.python.org/downloads/ lalu centang "Add python.exe to PATH".
    pause
    exit /b 1
)

if not exist "familiada_pygame.py" (
    echo [ERROR] File familiada_pygame.py tidak ditemukan di folder ini.
    pause
    exit /b 1
)

echo [1/3] Menginstal pygame dan pyinstaller...
python -m pip install --upgrade pip
python -m pip install pygame pyinstaller
if %errorlevel% neq 0 (
    echo [ERROR] Gagal menginstal dependensi Python.
    pause
    exit /b 1
)

echo.
echo [2/3] Mengompilasi menjadi dist\FamiliadaLED.exe...
set ADD_DATA_ARGS=
if exist "familiada.ttf" (
    set ADD_DATA_ARGS=%ADD_DATA_ARGS% --add-data "familiada.ttf;."
)
if exist "sfx" (
    set ADD_DATA_ARGS=%ADD_DATA_ARGS% --add-data "sfx;sfx"
)

python -m PyInstaller --noconfirm --onefile --windowed --name "FamiliadaLED" %ADD_DATA_ARGS% familiada_pygame.py
if %errorlevel% neq 0 (
    echo [ERROR] Proses build .exe gagal.
    pause
    exit /b 1
)

echo.
echo [3/3] Selesai! File tersedia di %cd%\dist\FamiliadaLED.exe
pause