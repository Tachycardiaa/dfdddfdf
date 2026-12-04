@echo off
cd /d "%~dp0"
if not exist "SurgicalCount.exe" (
  echo HATA: SurgicalCount.exe bulunamadi.
  pause
  exit /b 1
)
if not exist "best.pt" (
  echo HATA: best.pt modeli bulunamadi.
  echo Colab'dan indirdigin best.pt dosyasini EXE ile ayni klasore koy.
  pause
  exit /b 1
)
echo SurgicalCount basliyor, lutfen bekleyin...
"%~dp0SurgicalCount.exe" --camera 0 --conf 0.75
if errorlevel 1 (
  echo.
  echo Program bir hata ile kapandi. Yukaridaki mesajlari incele.
  pause
)
