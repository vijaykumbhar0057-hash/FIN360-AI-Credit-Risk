FIN360 AI | Desktop Control Centre
=================================
A launcher, not a new financial engine. It uses your existing Windows installations.

INSTALL
1. Stop existing Module 2 Streamlit sessions using Ctrl+C in their CMD windows.
2. Extract FIN360_Unified_Launcher.zip into C:\FIN360_AI. The launcher folder should be C:\FIN360_AI\FIN360_Launcher.
3. Double-click INSTALL_FIN360.bat (or run it in CMD). It creates FIN360 AI.lnk on your actual Windows Desktop via the current user's Windows Shell shortcut facility. It does not require admin rights or install any packages. If shortcut creation fails, double-click OPEN_FIN360.bat directly.
4. Double-click the desktop shortcut. The supporting CMD window stays open. Keep it open while using the launcher. If Tkinter is unavailable, the launcher tries a text menu. To explicitly use the text menu: OPEN_FIN360.bat --console.

USE
Applications tab: start one or both modules. Prefer the genuine UCI Module 2 version. The original Module 2 is also available, but cannot run at the same time as the upgraded Module 2 through the launcher because both use the same workflow database. Close independently started Module 2 servers yourself. The launcher manages only its own processes.
The browser opens once the server health endpoint responds. The health check verifies the server is responding, not every page or model. Open browser reopens the URL. Default ports are 8511, 8512 and 8513; a busy port is replaced with a free local port. A port selection race can still happen: check logs and restart if necessary. The servers bind to loopback (127.0.0.1). No public deployment.
View log opens a timestamped local log. Stop uses Windows taskkill on the exact managed process tree; this is forced termination, so finish any simulated review or export first. Closing the launcher asks before stopping servers. Never close the supporting CMD forcibly during a write. If the launcher is forcibly terminated, managed servers may continue running; stop them before restarting via their known process IDs/Task Manager. Do not kill all Python processes.
Resources tab: choose All resources, Module 1, Module 2, or Genuine research. Select a row and click Open selected or double-click. Missing rows indicate a file was not found at the expected path; use Copy path/Open containing folder to investigate. Reports open using Windows' file associations. Source folders, text guides, SQL, Excel and CSV files are available. Power BI refresh continues to use the original local source CSVs; keep folders in place. Optional baseline PBIX and integrated Excel workbook are listed but not assumed to exist. Excel opens original workbooks normally; use Save As before editing. No new PBIX/workbooks are created.
Help & diagnostics tab: project root, logs, instructions. CLI preflight: OPEN_FIN360.bat --check.

EXPECTED PROJECT LAYOUT
C:\FIN360_AI\FIN360_AI_Stage12\app.py and .venv\Scripts\python.exe
C:\FIN360_AI\FIN360_AI_Stage12\FIN360_Module1_Valuation.pbix
C:\FIN360_AI\FIN360_Module2_Final\streamlit_app.py and .venv\Scripts\python.exe
C:\FIN360_AI\FIN360_Module2_Final\streamlit_app_uci.py
C:\FIN360_AI\FIN360_Module2_Final\FIN360_Module2_Genuine_Research.pbix
C:\FIN360_AI\FIN360_Module2_Final\uci_integrated\FIN360_Module2_Genuine_Research_Master.xlsx (if created)
C:\FIN360_AI\FIN360_Launcher\OPEN_FIN360.bat

If paths differ, place the launcher beside the two project directories (not inside either). Source folder names are fixed to your previous installation instructions. If a PBIX was saved under a different filename, use the containing folder to open it, or update the catalog in launcher.py. This launcher uses project-default output directories, not output_rerun overrides. It does not execute pipelines, modify databases, retrain models, or refresh Power BI automatically. It is local educational software: no actual loan approval, genuine retail results are separate from corporate and synthetic data.

UNINSTALL
Close the launcher and stop its servers. Delete only the Desktop FIN360 AI shortcut and the FIN360_Launcher folder. Keep your module folders and saved reports. Logs are local; review before sharing.

TESTS
Run: OPEN_FIN360.bat --check
Run core tests from this folder: python -m unittest -v test_launcher
Core unit tests use a temporary dummy filesystem and a test HTTP server; no real project data modified. Native Windows shortcut creation, Tkinter rendering and actual Streamlit process shutdown require local validation.
