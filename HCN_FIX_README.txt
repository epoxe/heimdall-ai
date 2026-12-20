HEIMDALL 1.8.3 — HCN Now Playing Fix
For 1.8.2 Cinematic users: close HEIMDALL, extract all files in this small patch
over the root of the existing application folder, and run Launch.bat.
If using HEIMDALL.exe, rebuild with your existing Build_EXE.bat. PyInstaller
will discover the new hcn_metadata.py module automatically.
No reinstall, new dependencies, new assets or settings reset required.
The official HCN station endpoint now supplies artist/title while ON AIR;
the network-board endpoint and VLC are fallbacks. Refresh interval: 15 s.
