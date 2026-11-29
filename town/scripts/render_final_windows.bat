@echo off
REM Final render on your own PC (EEVEE uses the NVIDIA GPU). Resumable: rerun to continue; finished frames are skipped.
REM Set BLENDER to your blender.exe if it is installed somewhere else.
cd /d "%~dp0\.."
if "%BLENDER%"=="" set BLENDER=C:\Program Files\Blender Foundation\Blender 5.2\blender.exe
python scripts\fetch_assets.py
for %%S in (S01 S02 S03 S04 S05 S06 S07 S08 S09 S10 S11) do (
  "%BLENDER%" -b -P scripts\build.py -- %%S final
)
echo Done. Frames are in renders\final\
