@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Bu dosya sadece derleme yapilan Windows bilgisayarda Python 3.11 kuruluysa calisir.
  echo Hedef bilgisayarda Python olmasina gerek yok. Alternatif: GitHub Actions.
  pause
  exit /b 1
)
py -3.11 -m venv .venv
if errorlevel 1 goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install torch==2.5.1+cpu torchvision==0.20.1+cpu --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 goto :error
python -m pip install -r requirements-build.txt
if errorlevel 1 goto :error
python -m PyInstaller --noconfirm --clean --onefile --console --name SurgicalCount --collect-all ultralytics app.py
if errorlevel 1 goto :error
copy BASLAT_EXE.bat dist\
copy README_CALISTIRMA_TR.txt dist\
copy MODEL_BURAYA_KOY.txt dist\
echo EXE olustu: dist\SurgicalCount.exe
echo best.pt dosyasini dist klasorune koy.
pause
exit /b 0
:error
echo Derleme hatasi. Ustteki logu incele.
pause
exit /b 1
