@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  MEGA-AGENTTI - PAIVITA UUSIMPAAN VERSIOON
echo  Haetaan GitHubista: github.com/mpvaara/mega-agentti
echo ============================================
echo.
echo Ladataan uusin versio GitHubista...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference='Stop';" ^
  "$zipUrl='https://github.com/mpvaara/mega-agentti/archive/refs/heads/main.zip';" ^
  "$zipFile=\"$env:TEMP\mega-agentti-latest.zip\";" ^
  "$extractPath=\"$env:TEMP\mega-agentti-latest\";" ^
  "if (Test-Path $extractPath) { Remove-Item $extractPath -Recurse -Force };" ^
  "if (Test-Path $zipFile) { Remove-Item $zipFile -Force };" ^
  "Invoke-WebRequest -Uri $zipUrl -OutFile $zipFile -UseBasicParsing;" ^
  "Expand-Archive -Path $zipFile -DestinationPath $extractPath -Force;" ^
  "$src = Get-ChildItem -Path $extractPath -Directory | Select-Object -First 1;" ^
  "Get-ChildItem -Path $src.FullName -Filter '*.py' | ForEach-Object { Copy-Item $_.FullName -Destination \"%~dp0\" -Force; Write-Host ('Paivitetty: ' + $_.Name) };" ^
  "Get-ChildItem -Path $src.FullName -Filter '*.bat' | ForEach-Object { if ($_.Name -notlike 'Paivita*') { Copy-Item $_.FullName -Destination \"%~dp0\" -Force; Write-Host ('Paivitetty: ' + $_.Name) } };" ^
  "Get-ChildItem -Path $src.FullName -Filter '*.md' | ForEach-Object { Copy-Item $_.FullName -Destination \"%~dp0\" -Force; Write-Host ('Paivitetty: ' + $_.Name) };" ^
  "Remove-Item $zipFile -Force; Remove-Item $extractPath -Recurse -Force;" ^
  "Write-Host ''; Write-Host 'Valmista! Uusin versio ladattu.';"
echo.
echo --------------------------------------------
echo  Valmista! Nyt voit avata uusimman version
echo  tuplaklikkaamalla Kaynnista-Mega-Agentti-*.bat
echo --------------------------------------------
pause
