# Unity Editor for Steam Frame

**Experimental community installer · Linux ARM64 · MIT**  
This runs Unity’s Linux x86-64 Editor through FEX on Steam Frame. It is independent of Valve and Unity. No Editor, Hub, account data, license, or Steam binaries are included.

## Start in Desktop Mode

1. Extract the **whole** release folder on your Frame. Keep its files together. Use internal storage or an executable Linux filesystem such as ext4.
2. Open **Install Unity Editor.desktop** in Dolphin. If prompted, review it and allow launching. If KDE opens the file as text, right-click **install.sh**, choose **Properties → Permissions → Is executable**, then **Run in Konsole**. The setup itself is graphical.
3. Choose **Reuse** if you have the original microSD test installation. Otherwise choose **Download from Unity**, keep the suggested version, and select a storage folder with about 20 GiB free. Extraction takes several minutes. Leave the headset powered and connected. No root privileges required.
4. For a new install open **Licensing → Sign in through browser**. Use your own Unity account. If eligible, review the [Unity terms](https://unity.com/legal/editor-terms-of-service/software), then choose **Activate Unity Personal**. The activation confirmation explicitly accepts those terms. Do not share the sign-in link. Existing activations are left alone unless you request activation.
5. Select **Open or create a project**. For a first test choose **Create minimal project** and give it a new name. Existing users can choose **FrameMinimal**. Open only trusted projects. Unity projects can execute code during import.
6. For a Steam library entry, **exit Steam** from Desktop Mode and open **Unity Editor Setup (Frame) → Add Steam library shortcut**. Select your profile if asked, then restart Steam. Look in the Non-Steam library for **Unity Editor (Frame)**. No Steam restart is necessary for the KDE launcher.

### Everyday use

| Entry | Action |
| --- | --- |
| KDE → Unity Editor (Frame) | Choose a recent project, browse or start a minimal project |
| Steam → Unity Editor (Frame) | Reopen the last selected project. With no recent project, show the chooser |
| KDE → Unity Editor Setup (Frame) | Licensing, version management, shortcuts, repair, diagnostics, uninstall |

Use Desktop Mode first. If a card is missing, remount it at the original location. Use Setup to switch installations before opening projects from a different version. Back up before upgrades. Use **Install another version or reinstall** for side-by-side installs. **Check runtime and repair launchers** rewrites the launcher files and shortcuts after testing the Editor and CLI. It does not repair corrupt Unity binaries. Run the new release's installer and reuse the existing installation to update these scripts.

## Requirements and evidence

SteamOS ARM64 with Python 3.12+, Bash, curl, bsdtar, a working Xwayland display, KDialog (native KDE/Qt dialogs) or Zenity, xdg-open, a browser, and a credential store. The helper needs gcc, X11 development files, xwininfo and xprop. Optional move-to-Trash uses gio.

The original headset trial was outside [Unity’s supported Linux configurations](https://docs.unity3d.com/6000.3/Documentation/Manual/system-requirements.html). The manually tested setup ran **6000.6.0f1** with the Hub **4.0.4** package's CLI **1.0.1**. It activated Personal using a browser on a different computer and rendered the Scene view on Adreno 750. Play Mode and editing were observed. This automated installer and the Steam shortcut still need end-to-end verification on real hardware. Other releases may not work.

The Frame needs Valve’s installed FEX-Emu under ~/.local/share/Steam/steamapps/common, /usr/share/guestos/fex-mesa and its x86-64 Freedreno ICD, plus a populated SteamLinuxRuntime_sniper/var/tmp-*/usr/lib/x86_64-linux-gnu. If the GTK check fails, initialize Steam Linux Runtime 3 (sniper) by running a compatible Linux title and check again. This is a runtime cache and may be replaced by Steam. The installer does not install or patch SteamOS. A reused installation must contain both Editor/Unity and hub/usr/lib/unityhub/unity.

## Limits and troubleshooting

- The [release API](https://services.api.unity.com/unity/editor/release/v1/releases?platform=LINUX&version=6000.6.0f1) supplies the exact version, size, HTTPS URL and integrity value. The tested version uses MD5 for transfer integrity. The [Hub package](https://docs.unity.com/en-us/hub/install-hub-linux) is pinned by SHA-256. Re-run setup after network interruption to resume downloads. New versions use fresh folders and are registered only after both probes pass.
- Startup forces Vulkan, disables Burst compilation and requests two job workers. The default new project crashed on the trial Frame during script compilation. A minimal manifest opened. Those changes were tested together. Minimal projects lack many built-in packages, including physics. Missing-component warnings are possible. Do not use an unbacked-up production project.
- A visible laser does not guarantee mouse delivery. Secondary windows may block the Editor in headset mode. Try Desktop Mode. The optional **experimental dialog helper** centers matching same-process X11 dialogs in the main window. It does not press buttons. Disable in Setup for the next launch if focus or geometry behaves unexpectedly. It cannot handle every popup. Only the underlying reparenting technique was visually tested using a sample window.
- Exit code 198 indicates no valid license. Use Setup → Licensing. The standalone licensing client can occasionally disconnect. The launcher never auto-accepts terms, stores credentials itself, or copies license files. The toolbar’s services sign-in is separate.
- **Show logs** opens ~/.local/share/frame-unity. Editor.log and startup.log are replaced on each launch. Review logs for private paths and identifiers before sharing. The GTK PNG cache is rebuilt under ~/.cache/frame-unity each launch. Steam and desktop entries share a single-session lock.
- The Steam integration edits the selected account’s binary shortcuts.vdf while Steam is closed. It backs up existing files next to the original as shortcuts.vdf.frame-backup-* and rejects unrecognized data. To recover, exit Steam, preserve the current file, and copy the desired backup over shortcuts.vdf. If Steam is running, exit it manually or use KDE only.
- **Uninstall** removes managed launcher files and registered shortcuts. Exit Steam first. Managed Editor directories can optionally be moved to Trash, subject to filesystem support. Imported installations are never removed. Keep your projects outside installation directories. Inspect folders before agreeing to trash them. Logs, download caches, backups, licenses and Unity account data may remain. Return licenses through Unity before removing the CLI if needed.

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
