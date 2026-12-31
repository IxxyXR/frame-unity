# Frame VR Starter

Local development preview for Unity 6000.6.0f1 on Steam Frame. Requires the frame-unity installation with the ARM build helpers enabled, SteamVR and a working Unity license. The desktop entry launches one editable project. It leaves Play Mode under your control.

## Prepare from source

The repository contains the generator and launcher. The native libraries are built separately. Skip this step if using a prepared local archive.

Run `bash build-native.sh` from this directory in an x86-64 Linux environment with Git, curl, Python 3, CMake 3.20+, a C++20 toolchain, Make, Vulkan headers and X11 development headers. Use a Steam Linux Runtime sniper SDK for guest compatibility. On Apple Silicon use a linux/amd64 container with this folder mounted writable. The script downloads pinned dependencies, checks the Vulkan layer source digest and stages the libraries and notices in this folder. Transfer the entire prepared folder to the Frame, including the ignored files. Git alone will omit them.

## Install on the Frame

Close any running Editor. Extract this folder on the Frame, open a terminal there and run `bash install.sh`. The script reads the active Editor from frame-unity, builds the project from its installed blank URP template, and adds **Unity – Frame VR Starter** to the Linux applications menu under Development. It stops if the project, menu entry or launcher already exists.

Open that entry to use the project at `~/Unity Projects/Frame VR Starter`. The launcher's Vulkan and OpenXR environment is scoped to that Editor process. Opening the project through the ordinary Unity launcher skips this setup. The first import can take a while. Allow package downloads to finish.

## Check Play Mode

1. Confirm that `Assets/Scenes/Empty.unity` opens with just Main Camera. Open that scene manually if necessary.
2. Press Play. Expect a uniform dark blue view with no objects, lights, interaction toolkit or controller models. The camera reads the LinuxXR center-eye pose before rendering. A uniform view alone cannot demonstrate head tracking.
3. Look for a FrameXR message reporting UniversalRenderPipelineAsset, two passes and a received head pose in `~/.local/share/frame-unity-urp/Editor.log`. Check `~/.cache/linuxxr/linuxxr.log` for session focus and submitted frames.
4. Stop Play. Check that the desktop returns and the log reports that FrameXR stopped. Repeat once to check session teardown and restart.

The starter uses URP forward rendering, 2× MSAA, HDR off, the Unity Input System package and direct LinuxXR display and input subsystems. The launcher seeds device origin, multipass and 0.65 render scale in Library/LinuxXR on first launch. The global SteamVR configuration is unchanged.

## Local validation

Run `bash test-local.sh /path/to/com.unity.template.urp-blank-17.2.1.tgz` for an isolated installer check. This simulates the installed paths and skips the Linux-specific move option. Generate a fresh project with `python3 create.py /path/to/template.tgz /path/to/new-project`. Run the matching Unity Editor with `-batchmode -nographics -quit -projectPath /path/to/new-project -executeMethod StarterCheck.Validate` to check the scene and active pipeline. This check opens the scene explicitly. Only a live headset can validate the Linux XR session.

## Native components

The build uses the same source revisions as the local Frame probe. The generated dependencies have their own licenses and notices.

- [LinuxXR 0.3.3](https://github.com/Tyroonis/UnityXR-Linux/tree/ed06f1c2a9d816164b231d538349f08674bbc740) and the Vulkan timeline semaphore layer based on its SteamVR instructions. The build fetches the [layer source](https://github.com/Stridemann/Unity-XR-on-Linux-for-Meta-Quest/blob/cfc8ede76481a88b427e0eb8e3e8a26406da868d/NativeFix/vulkan_layer/force_timeline_sem.c).
- [Khronos OpenXR loader 1.1.49](https://github.com/KhronosGroup/OpenXR-SDK-Source/tree/47c4761d05b27f884247480ac3fb8a6657907325).
