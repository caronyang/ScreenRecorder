@echo off
rem ============================================================
rem  Screen Recorder - build app folder + installer (ASCII-safe)
rem  Usage: run build.bat from command prompt / double-click
rem ============================================================
setlocal
cd /d "%~dp0"

echo [1/3] PyInstaller build...
".venv\Scripts\python.exe" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onedir ^
    --windowed ^
    --name ScreenRecorder ^
    --icon assets\icon.ico ^
    --add-data "assets;assets" ^
    --collect-all av ^
    --collect-all dxcam ^
    --collect-data sounddevice ^
    main.py
if errorlevel 1 (
    echo BUILD FAILED
    exit /b 1
)

echo [2/3] selftest...
"dist\ScreenRecorder\ScreenRecorder.exe" --selftest
set ST=%errorlevel%
echo selftest exit code = %ST%
if not "%ST%"=="0" (
    echo SELFTEST FAILED, see %%TEMP%%\screenrecord_selftest.log
    exit /b %ST%
)

echo [3/3] Installer...
set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
    %ISCC% installer.iss
    if errorlevel 1 echo INSTALLER FAILED
) else (
    echo Inno Setup not found - skipping installer
)

echo DONE: %cd%\dist\ScreenRecorder\ScreenRecorder.exe
exit /b 0
