# Frame VR Starter

Experimental test for Unity 6000.6.0f1 on Steam Frame. All three Linux x86-64 libraries are included. No compilation tools are needed. The camera-only scene passed validation on the Mac. VR Play Mode with this URP project still needs testing on the Frame.

## Install on the Frame

1. Follow the [Editor setup guide](../README.md) and activate Unity. With the Editor closed, open **Unity Editor Setup (Frame)**, select 6000.6.0f1 and choose **Enable experimental ARM64 compilation and XML fix**. If the menu says **Disable**, it is already enabled.
2. On the Frame’s Linux desktop, [download the current ZIP](https://github.com/IxxyXR/frame-unity/archive/refs/heads/main.zip) and extract it. Alternatively copy the complete extracted `vr-starter` folder from your computer. The Mac installer handles the base Editor only.
3. Close any running Editor and leave SteamVR available. Open a terminal **inside the extracted vr-starter folder** and run `bash install.sh`. The installer checks the libraries, creates a project from Unity’s installed blank URP template and registers **Unity – Frame VR Starter** under Development. It stops if the project, menu entry or launcher already exists.
4. Open **Unity – Frame VR Starter** from the Linux applications menu to use the project at `~/Unity Projects/Frame VR Starter`. The launcher's Vulkan and OpenXR environment is scoped to that Editor process. Opening the project through the ordinary Unity launcher skips this setup. The first import can take a while. Allow package downloads to finish.

## Check Play Mode

1. Confirm that `Assets/Scenes/Empty.unity` opens with just Main Camera. Open that scene manually if necessary.
2. Press Play. Expect a uniform dark blue view with no objects, lights, interaction toolkit or controller models. The camera reads the LinuxXR center-eye pose before rendering. A uniform view alone cannot demonstrate head tracking.
3. Look for a FrameXR message reporting UniversalRenderPipelineAsset, two passes and a received head pose in `~/.local/share/frame-unity-urp/Editor.log`. Check `~/.cache/linuxxr/linuxxr.log` for session focus and submitted frames.
4. Stop Play. Check that the desktop returns and the log reports that FrameXR stopped. Repeat once to check session teardown and restart.

The starter uses URP forward rendering, 2× MSAA, HDR off, the Unity Input System package and direct LinuxXR display and input subsystems. The launcher seeds device origin, multipass and 0.65 render scale in Library/LinuxXR on first launch. The global SteamVR configuration is unchanged.

## Report a test

[Open an issue](https://github.com/IxxyXR/frame-unity/issues) with your SteamOS, SteamVR and Unity versions, the last successful step, any error message and whether a second Play session worked. Include relevant log excerpts after removing personal paths, tokens and account details.

## Local validation

Run `bash test-local.sh /path/to/com.unity.template.urp-blank-17.2.1.tgz` for an isolated installer check. This simulates the installed paths and skips the Linux-specific move option. Generate a fresh project with `python3 create.py /path/to/template.tgz /path/to/new-project`. Run the matching Unity Editor with `-batchmode -nographics -quit -projectPath /path/to/new-project -executeMethod StarterCheck.Validate` to check the scene and active pipeline. This check opens the scene explicitly. Only a live headset can validate the Linux XR session.

## Optional native rebuild for maintainers

See the [component licenses and corresponding source](THIRD_PARTY_NOTICES.md). To rebuild, run `bash build-native.sh` here in an x86-64 Steam Linux Runtime sniper SDK with Git, Python 3, CMake 3.20+, a C++20 toolchain, Make, Vulkan and X11 development headers. This uses the bundled LinuxXR source and Vulkan layer, fetches pinned OpenXR sources and Unity provider headers, then replaces the binaries and SHA256SUMS.
