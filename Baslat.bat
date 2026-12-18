@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 5. Sinif BTY Etkinlik Portali baslatiliyor...
where py >nul 2>nul
if %errorlevel%==0 (
    py server.py %1
) else (
    python server.py %1
)
pause
