# Native components for Frame VR Starter

The repository's MIT license covers the original installer code. These Linux x86-64 components retain their own terms. File digests are in SHA256SUMS. The libraries were built in a Steam Linux Runtime sniper SDK.

## LinuxXR 0.3.3

Copyright (C) 2026 Tyroonis. See [GPL-3.0-or-later](LICENSE-LinuxXR) and the additional permission below.

The [corresponding native source and scripts](LinuxXR-source.tar.gz) are included alongside the binary. They come from [UnityXR-Linux at ed06f1c](https://github.com/Tyroonis/UnityXR-Linux/tree/ed06f1c2a9d816164b231d538349f08674bbc740) without changes. See [build-native.sh](build-native.sh) for the build commands. The header fetch script downloads [Unity XR provider headers](https://github.com/ValveSoftware/unity-xr-plugin/tree/a30a0100daacef8c3f0290ce5b179c8a1148abb0/CommonHeaders/ProviderInterface) under the [Unity Companion License](LICENSE-Unity-Companion.md). These headers are used at build time.

### Additional permission under GNU GPL version 3, section 7

LinuxXR may be linked and combined with the Unity Editor, the Unity engine runtime and the Unity XR SDK headers
(provided under the Unity Companion License), and the licensors of LinuxXR permit this linking and combining
and the conveying of the resulting work.

## OpenXR loader 1.1.49

Built from [Khronos OpenXR-SDK-Source](https://github.com/KhronosGroup/OpenXR-SDK-Source/tree/47c4761d05b27f884247480ac3fb8a6657907325) under [Apache 2.0](LICENSE-Khronos), including [JsonCpp](LICENSE-jsoncpp). This build replaces the loader version described in the upstream LinuxXR package notes.

## Vulkan timeline semaphore layer

Copyright (c) 2026 Stridemann. [MIT license](LICENSE-Timeline). The [included source](layer/force.c) is unchanged from [the pinned upstream revision](https://github.com/Stridemann/Unity-XR-on-Linux-for-Meta-Quest/blob/cfc8ede76481a88b427e0eb8e3e8a26406da868d/NativeFix/vulkan_layer/force_timeline_sem.c).
