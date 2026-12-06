@echo off
chcp 65001 >nul
setlocal

set "FFMPEG=%~dp0tools\hlae\ffmpeg\bin\ffmpeg.exe"
if not exist "%FFMPEG%" set "FFMPEG=D:\HLAE\ffmpeg\bin\ffmpeg.exe"
if not exist "%FFMPEG%" set "FFMPEG=C:\Program Files (x86)\HLAE FFMPEG\ffmpeg\bin\ffmpeg.exe"
if not exist "%FFMPEG%" set "FFMPEG=C:\Program Files (x86)\HLAE\ffmpeg\bin\ffmpeg.exe"
if not exist "%FFMPEG%" (
    for %%F in (ffmpeg.exe) do set "FFMPEG=%%~$PATH:F"
)

set "INPUT_MP4=%~dp0raw.mp4"
if not exist "%INPUT_MP4%" set "INPUT_MP4=%~dp0raw.mov"
set "INPUT_WAV=%~dp0audio.wav"
set "OUTPUT=%~dp0output.mp4"

echo ============================================
echo   Merge raw.mp4/mov + audio.wav -^> output.mp4
echo ============================================

if not exist "%INPUT_MP4%" (
    echo [ERROR] Cannot find %~dp0raw.mp4 or raw.mov
    pause
    exit /b 1
)

if not exist "%INPUT_WAV%" (
    echo [ERROR] Cannot find %INPUT_WAV%
    pause
    exit /b 1
)

if not exist "%FFMPEG%" (
    echo [ERROR] Cannot find ffmpeg.exe. Please configure FFmpeg in CS2 HLAE Studio Workbench.
    pause
    exit /b 1
)

echo  Video:  %INPUT_MP4%
echo  Audio:  %INPUT_WAV%
echo  Output: %OUTPUT%
echo.
echo  Merging...

"%FFMPEG%" -y -i "%INPUT_MP4%" -i "%INPUT_WAV%" -c:v copy -c:a aac -b:a 192k -shortest "%OUTPUT%"

if errorlevel 1 (
    echo.
    echo [FAILED] ffmpeg exited with an error.
) else (
    echo.
    echo [DONE] Output saved to: %OUTPUT%
)

pause
endlocal
