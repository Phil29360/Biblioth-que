@echo off
title Creation du raccourci Ma Bibliotheque
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w = New-Object -ComObject WScript.Shell; $p = [Environment]::GetFolderPath('Desktop') + '\Ma Bibliotheque.lnk'; $s = $w.CreateShortcut($p); $s.TargetPath = '%~dp0Lancer_Bibliotheque.bat'; $s.IconLocation = '%~dp0icone.ico'; $s.WorkingDirectory = '%~dp0'; $s.Save(); Write-Host ''; Write-Host 'Raccourci cree sur le bureau !'; Write-Host ('  -> ' + $p)"
echo.
pause
