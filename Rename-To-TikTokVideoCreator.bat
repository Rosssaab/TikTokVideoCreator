@echo off
REM Close Cursor first, then run this from anywhere.
set "SRC=C:\PythonApps\PocketLawyer-TikTok"
set "DST=C:\PythonApps\TikTokVideoCreator"
if exist "%DST%" (
  echo Target already exists: %DST%
  exit /b 1
)
if not exist "%SRC%" (
  echo Source not found: %SRC%
  exit /b 1
)
ren "%SRC%" "TikTokVideoCreator"
if errorlevel 1 (
  echo Rename failed — close Cursor and any terminals using the folder, then retry.
  exit /b 1
)
echo Renamed to %DST%
echo Reopen that folder in Cursor as your workspace.
pause
