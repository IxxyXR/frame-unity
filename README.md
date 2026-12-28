# Unity Editor for Steam Frame

**Experimental community installer · Linux ARM64 · MIT**  
This runs Unity’s Linux x86-64 Editor through FEX on Steam Frame. It is independent of Valve and Unity. No Editor, Hub, account data, license, or Steam binaries are included.

## Install from a Mac with Frame Control

Use the normal Steam Frame headset interface. Leave Steam running. The host installer needs Python 3.9+ and a compatible Frame Control installation at `/Applications/Frame Control.app` with its built-in Steam shortcuts helper.

1. Extract the entire project on the Mac. Connect one awake headset in Frame Control.
2. Open **Install via Frame Control.command** on the Mac. Review the script before allowing it to run. It checks the existing connection, transfers the launcher files and registers two non-Steam entries for the current Steam user. It does not download Unity to the Mac. Running it again refreshes the launcher without duplicating the entries.
3. In the headset, search your Steam library for **Unity Editor Setup (Frame)**. Open it first. If the installer finds the original microSD test installation, select **Reuse**. Otherwise choose **Download from Unity**, keep the suggested Editor version and select a storage folder with about 20 GiB free. Keep the headset powered and connected during extraction.
4. On a new install, use **Licensing → Sign in through browser**. You can select the private sign-in link and use a browser on another device. Only use your own account. If eligible, review the [Unity terms](https://unity.com/legal/editor-terms-of-service/software) before choosing **Activate Unity Personal**. The confirmation explicitly accepts those terms.
5. Select **Open or create a project**. Choose **FrameMinimal** if available, or create a minimal project in a new folder. Only open trusted projects. Unity can execute code during import.
6. Close Unity normally before switching launchers. Open **Unity Editor (Frame)** in Steam to reopen the last project. After setup, the shortcuts run locally on the headset without the Mac.

### Two Steam library entries

| Entry | Action |
| --- | --- |
| Unity Editor (Frame) | Reopen the last project, or show the chooser if none was selected |
| Unity Editor Setup (Frame) | Choose a project, sign in, manage versions, repair launchers or uninstall |

Only one session can run at once. If a card is missing, remount it at the original location. Use Setup to switch versions before opening projects. Back up real work before upgrades. **Install another version or reinstall** creates a separate installation. **Check runtime and repair launchers** tests the Editor and CLI and rewrites local launcher files. Rerun the Mac installer to restore the Steam library entries.

The Mac installer uses Frame Control’s active SSH session and its installed `steam_shortcuts.py` helper. The helper stays outside this distribution. Future Frame Control versions may change that interface. To verify the current entries, run `python3 frame_control.py --verify` on the Mac. To remove only the two matching entries, run `python3 frame_control.py --remove`. Removing launcher files from the headset is a separate action in Setup. The original .desktop and install.sh entry points remain available for environments with a Linux file manager.

## Requirements and evidence

SteamOS ARM64 with Python 3.12+, Bash, curl, bsdtar, a working Xwayland display, KDialog (native KDE/Qt dialogs) or Zenity, xdg-open, a browser, and a credential store. The helper needs gcc, X11 development files, xwininfo and xprop. Optional move-to-Trash uses gio.

The original headset trial was outside [Unity’s supported Linux configurations](https://docs.unity3d.com/6000.3/Documentation/Manual/system-requirements.html). The manually tested setup ran **6000.6.0f1** with the Hub **4.0.4** package's CLI **1.0.1**. It activated Personal using a browser on a different computer and rendered the Scene view on Adreno 750. Play Mode and editing were observed. On an attached Frame the installer adopted the existing microSD copy, Steam launched FrameMinimal with Vulkan and the Setup shortcut opened its management menu. A fresh multi-gigabyte download, browser activation through the new UI, and persistence after a reboot remain unverified. Other releases may not work.

The Frame needs Valve’s installed FEX-Emu under ~/.local/share/Steam/steamapps/common, /usr/share/guestos/fex-mesa and its x86-64 Freedreno ICD, plus a populated SteamLinuxRuntime_sniper/var/tmp-*/usr/lib/x86_64-linux-gnu. If the GTK check fails, initialize Steam Linux Runtime 3 (sniper) by running a compatible Linux title and check again. This is a runtime cache and may be replaced by Steam. The installer does not install or patch SteamOS. A reused installation must contain both Editor/Unity and hub/usr/lib/unityhub/unity.

## Limits and troubleshooting

- The [release API](https://services.api.unity.com/unity/editor/release/v1/releases?platform=LINUX&version=6000.6.0f1) supplies the exact version, size, HTTPS URL and integrity value. The tested version uses MD5 for transfer integrity. The [Hub package](https://docs.unity.com/en-us/hub/install-hub-linux) is pinned by SHA-256. Re-run setup after network interruption to resume downloads. New versions use fresh folders and are registered only after both probes pass.
- Startup forces Vulkan, disables Burst compilation and requests two job workers. The default new project crashed on the trial Frame during script compilation. A minimal manifest opened. Those changes were tested together. Minimal projects lack many built-in packages, including physics. Missing-component warnings are possible. Do not use an unbacked-up production project.
- A visible laser does not guarantee mouse delivery. Secondary windows may block the Editor in headset mode. Check for an active dialog in Frame Control. A previous unclean exit can leave a Scene Backup Detected prompt. Resolve it before launching again. The installer never deletes scene backups or automatically answers that prompt. The optional **experimental dialog helper** centers matching same-process X11 dialogs in the main window. It does not press buttons. Disable in Setup for the next launch if focus or geometry behaves unexpectedly. It cannot handle every popup. A live test confirmed the helper displayed an otherwise hidden licensing warning inside the Editor panel. Some prompts, including startup recovery dialogs, appear before the helper can attach.
- Steam starts both launchers without its overlay preloads and injected Vulkan layers. The wrapper requests conservative FEX memory ordering and disables .NET tiered compilation for child processes. One restart kept the license process alive past an earlier crash. This short test does not establish long-term stability.
- Exit code 198 indicates no valid license. Use Setup → Licensing. The standalone licensing client can occasionally disconnect. The launcher never auto-accepts terms, stores credentials itself, or copies license files. The toolbar’s services sign-in is separate.
- **Show logs** opens ~/.local/share/frame-unity. Editor.log and startup.log are replaced on each launch. Review logs for private paths and identifiers before sharing. The GTK PNG cache is rebuilt under ~/.cache/frame-unity each launch. Steam and desktop entries share a single-session lock.
- The optional offline Steam fallback for other Linux sessions edits the selected account’s binary shortcuts.vdf while Steam is closed. It backs up existing files next to the original as shortcuts.vdf.frame-backup-* and rejects unrecognized data. To recover, exit Steam, preserve the current file, and copy the desired backup over shortcuts.vdf. The Frame Control route does not edit this file directly.
- **Uninstall** removes managed launcher files. After uninstalling, use the Mac removal command above for the live Steam entries. For legacy offline shortcuts only, exit Steam before uninstalling. Managed Editor directories can optionally be moved to Trash, subject to filesystem support. Imported installations are never removed. Keep your projects outside installation directories. Inspect folders before agreeing to trash them. Logs, download caches, backups, licenses and Unity account data may remain. Return licenses through Unity before removing the CLI if needed.

## Development

No pip packages are required. Run the following from the repository root. CLI install/adopt require a trusted path, and neither activates a license nor changes Steam shortcuts.

~~~sh
python3 -m unittest discover -s tests -v
python3 app.py doctor
python3 app.py install --version 6000.6.0f1 --path /path/to/existing/storage
python3 app.py adopt --path /path/to/existing/installation
python3 app.py launch --path /path/to/project
python3 app.py manage
~~~

The graphical entry point and CLI use engine.py for release and installation operations. steam.py contains the offline shortcut reader/writer, and ui.py selects native dialogs. assets/frame-unity.sh prepares the Linux environment for Unity and its CLI. To exercise changes on a headset, verify setup, cold launch after a reboot, Steam shortcut, controller menus, project save/reopen and uninstall with a disposable profile and project. Report the SteamOS version, Editor version and redacted errors with bug reports.

## Packaging and contributions

Run `python3 package.py` to build frame-unity.zip and a SHA-256 sidecar. The archive contains an explicit list of source and setup files. The included GitHub Actions workflow checks Python tests, shell scripts, C syntax and desktop metadata on Ubuntu, then builds an artifact. It does not publish a release or install Unity. Please include regression tests for installer changes. Never attach unredacted sign-in links, account information, private projects or headset passthrough images to issues.

This project uses the MIT license for its own source code. Unity and Steam are trademarks of their respective owners. Their separate software terms apply.
