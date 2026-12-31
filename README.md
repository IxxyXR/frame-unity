# Unity Editor for Steam Frame

**Experimental community installer · Linux ARM64 · MIT**  
This runs Unity’s Linux x86-64 Editor through FEX on Steam Frame. It is independent of Valve and Unity. No Editor, Hub, account data, license, or Steam binaries are included.

## Experimental VR starter

The optional [Frame VR Starter](vr-starter/README.md) generates an empty URP project with a single XR camera and its own Linux desktop launcher. It uses LinuxXR and the Input System without XR Interaction Toolkit. The Mac Editor validated the scene. Steam Frame Play Mode validation is pending. The [current download](https://github.com/IxxyXR/frame-unity/archive/refs/heads/main.zip) includes the prebuilt Linux libraries and their [licenses and sources](vr-starter/THIRD_PARTY_NOTICES.md). Install the Editor first, then follow the starter guide on the Frame. The Mac installer does not transfer the optional starter.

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

### Experimental support for larger projects

With Unity closed, rerun **Install via Frame Control.command** to refresh the launcher. On the Frame, open **Unity Editor Setup (Frame)**, select Unity 6000.6.0f1 and choose **Enable experimental ARM64 compilation and XML fix**. Allow about 250 MB of downloads and 500 MB of temporary free space in your home directory. Launch the project through the usual Steam or Linux desktop shortcut. Use **Disable experimental ARM64 compilation and XML fix** in Setup to revert on the next launch. The setting is per installation. The downloaded tools remain in `~/.local/share/frame-unity/arm-8.0.21-roslyn-8.0.318` for reuse. You can remove that folder after disabling the option and closing Unity.

This experiment addresses three failures seen during an Open Brush import.

* **BuildProgram exit 134** with `ArgumentOutOfRangeException`, `chunkLength` and `Bee.Serialization.ObjectsFromDisk`. The translated .NET runtime failed reading a valid 11 MB build input. Setup verifies Microsoft’s Linux ARM64 runtime and SDK archives with pinned SHA-512 digests and extracts .NET 8.0.21 and the Roslyn compiler from SDK 8.0.318. ScriptCompilationBuildProgram, the C# compiler, its server and the IL postprocessor runner switch to ARM64. The Editor and other tools still use FEX. The launcher requests two Bee workers and limits .NET processor count to one to reduce peak load.
* **Signal 11 during COLLADA import** in `FbxReaderCollada` and libxml2. Importing Open Brush’s `gimbal.dae` alone reproduced the crash. The launcher redirects the guest’s libxml2.so and libxml2.so.16 lookups to Steam Linux Runtime sniper’s libxml2.so.2. Two clean imports of the same asset succeeded. These library versions have different ABIs. Other plug-ins or importers may depend on newer functions and fail with this workaround.
* **IL postprocessing fails with a disconnected gRPC socket**. On Open Brush, the translated runner exited with an access violation in Mono.Cecil while processing Assembly-CSharp.dll. Restarting the runner and changing .NET optimization and GC settings did not resolve it. Look at the runner output as well as the Bee log. Postprocessing remains enabled.

Bubblewrap mounts temporary launchers over the SDK’s dotnet executable and Unity.ILPP.Runner for this launch only. It leaves Unity’s files intact and requires working user namespaces. It provides no isolation from untrusted project code. The Hub CLI and licensing setup use their usual paths. Test with a disposable project first. A successful script build or model import alone cannot establish that a whole project will open, enter Play Mode or build a player.

**Reproduction notes for maintainers**. Keep the Editor closed while testing a large project. Save its Bee input and run the logged ScriptCompilationBuildProgram command in a disposable working directory with read-only project sources and private Library, HOME and temporary directories. Compare the translated and native hosts on the same input. For the model test, create a fresh empty project with the matching Editor version, the model and its meta file, and one MonoBehaviour. Run the launcher in batch mode with `-nographics -quit -job-worker-count 1 -import-worker-count 0`. Check for a successful Bee build, an import result for the model and exit code 0. With unrestricted Bee parallelism one run compiled and imported but logged signal 11 and timed out. The two-worker run passed all three checks.

A separate Open Brush error, CS0234 at UsdAsset.cs line 273 in the tested USD fork, appeared once compilation progressed. In the isolated build, changing `UnityEditor.Experimental.SceneManagement.PrefabStageUtility` to `UnityEditor.SceneManagement.PrefabStageUtility` let this assembly compile. Use a compatible package revision or fix the dependency in its own source. The installer never patches project packages.

### How the experimental IL postprocessor works

On first use the launcher creates a private folder named `ilpp-6000.6.0f1` inside the ARM tools directory. It reads Unity’s installed Linux x64 ReadyToRun assemblies, skips framework libraries supplied by the ARM runtime and checks the remaining images for the expected managed header and ReadyToRun signature. In local copies it sets the machine field to ARM64 and clears the managed native header directory so .NET compiles the existing intermediate language on the Frame. No Unity assemblies are included in this repository. The Editor installation stays unchanged. Disabling the experiment restores the standard runner on the next launch. If you replace the Editor with a different build of the same version, close Unity and remove the private IL postprocessor folder before retrying.

The test used the Editor’s original x64 Bee backend and ILPP trigger, an ARM64 runner on a private socket and a disposable working directory. With the USD change described above, the cached Open Brush script build completed all 2,034 steps and produced 192 assemblies. This test used a single Bee worker. It did not load the full project in the graphical Editor.

To verify the runner independently of cached postprocessing results, repeat the build with an empty directory mounted over the disposable graph’s post-processed output directory. Using the packaged runner, all 188 postprocessing actions ran again and each DLL matched the corresponding first-build output byte for byte. A separate disposable Editor test confirmed that Unity launched the ARM64 runner, compiled a MonoBehaviour, imported the COLLADA model and exited with code 0.

If Unity enters Safe Mode with `Bee.Tools.HostPlatform` and `Executable uname could not be found or opened`, check the Editor process environment. On the Frame, a session with no exported PATH failed even with /usr/bin/uname present. The launcher and ARM helpers now explicitly export a search path including /usr/bin and /bin. Refresh the launcher with Unity closed and reopen the project. The same Open Brush input produced a 62 MB build graph after this change.
