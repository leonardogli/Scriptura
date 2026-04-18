@echo off
echo.
echo  ✦ Scriptura — BACKUP Server
echo  ──────────────────────────────────────
echo.
echo  This is the BACKUP server. Run it on a second machine.
echo  It syncs from the primary (localhost:8080 by default).
echo.
echo  To point at a different machine:
echo    set PRIMARY_HOST=192.168.1.10
echo    then run this script again
echo.
if "%PRIMARY_HOST%"=="" (
  echo  Primary: localhost:8080  ^(same machine — for testing^)
) else (
  echo  Primary: %PRIMARY_HOST%:8080
)
echo  Backup:  this machine at port 8081
echo.
python server_backup.py
pause
