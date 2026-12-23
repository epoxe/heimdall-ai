@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Install.bat first.
 goto fail
)
.venv\Scripts\python.exe -m PyInstaller --version || goto fail
if exist "build\HEIMDALL" rmdir /s /q "build\HEIMDALL"
if exist "dist\HEIMDALL" rmdir /s /q "dist\HEIMDALL"
if exist "dist\HEIMDALL.exe" del /f /q "dist\HEIMDALL.exe"
if exist "dist\HEIMDALL.exe" goto fail
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --clean --windowed --noupx --name HEIMDALL --add-data "heimdall_assets;heimdall_assets" --add-data "rhubarb;rhubarb" --icon "heimdall_assets\heimdall.ico" --add-data "Sound_Previews;Sound_Previews" --add-data "sc_official_5_0.desc;." --exclude-module qwen_tts --exclude-module torch --exclude-module transformers --collect-all kokoro_onnx --collect-all phonemizer --collect-all espeakng_loader --collect-all piper --collect-all onnxruntime --collect-all vosk --collect-all pyttsx3 --collect-all sounddevice --collect-all pydirectinput --collect-all grpc --collect-all moderngl --collect-all glcontext --hidden-import vlc --hidden-import win32cred --hidden-import pythoncom --hidden-import pywintypes --hidden-import pyttsx3.drivers --hidden-import pyttsx3.drivers.sapi5 --hidden-import PIL.WebPImagePlugin --hidden-import PIL.ImageGrab --hidden-import moderngl --hidden-import glcontext --hidden-import avatar3d app.py || goto fail
if not exist "dist\HEIMDALL.exe" goto fail
.venv\Scripts\python.exe -c "from PyInstaller.archive.readers import CArchiveReader; a=CArchiveReader(r'dist\HEIMDALL.exe'); names={n.replace(chr(92),'/').lower().split('/')[-1] for n in a.toc}; assert 'python311.dll' in names, 'Missing Python runtime'; assert {'animations.json','clips.json','extra_clips.json','idle_clips189.json','gesture_i189_instrument_check.webp','gesture_i189_eye_roll.webp','gesture_i189_sigh.webp','gesture_i189_wink.webp','gesture_x_laugh_open.webp','gesture_x_yawn.webp','gesture_x_smirk.webp','bifrost_ring.png','pose_x.webp','rhubarb.exe','norseline_logo.png','heimdall_sprite_atlas.png','idle.png','speak_high.png','alert.png','coffee_sip.png','disappoint.png','facepalm.png','heimdall_master.png','heimdall_bust.npz','sc_official_5_0.desc','b3_dark_computer.wav','r5_sinister_heavy_laugh.wav'} <= names, 'Missing application assets'; print('Embedded runtime and assets verified.')" || goto fail
echo Build complete: "%CD%\dist\HEIMDALL.exe"
echo Speech models remain in LOCALAPPDATA; run Install.bat on the build PC first.
pause
exit /b 0
:fail
echo Build failed. Review the errors above. No successful build is being reported.
pause
exit /b 1
