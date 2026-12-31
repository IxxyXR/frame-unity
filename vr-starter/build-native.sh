#!/bin/bash
# Build in an x86-64 Linux SDK compatible with the Editor's FEX guest.
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'Use an x86-64 Linux build environment.' >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
checkout() {
    git init -q "$work/$1"
    git -C "$work/$1" fetch --depth=1 "https://github.com/$2.git" "$3"
    git -C "$work/$1" checkout -q --detach "$3"
}
checkout sdk KhronosGroup/OpenXR-SDK-Source 47c4761d05b27f884247480ac3fb8a6657907325
checkout lx Tyroonis/UnityXR-Linux ed06f1c2a9d816164b231d538349f08674bbc740
bash "$work/lx/scripts/fetch-unity-headers.sh"
curl -fsSL https://raw.githubusercontent.com/Stridemann/Unity-XR-on-Linux-for-Meta-Quest/cfc8ede76481a88b427e0eb8e3e8a26406da868d/NativeFix/vulkan_layer/force_timeline_sem.c -o "$work/force.c"
echo "671e364eff4c37218d7326e5b68226eae8bedd1fc4e62b474ff82e760d5090f5  $work/force.c" | sha256sum -c -
cc -fPIC -shared -o "$work/force.so" "$work/force.c" -ldl
cmake -S "$work/sdk" -B "$work/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_API_LAYERS=OFF -DBUILD_TESTS=OFF
cmake --build "$work/build" --target openxr_loader -j2
cmake -S "$work/lx/native" -B "$work/plugin" -DCMAKE_BUILD_TYPE=Release \
    -DOPENXR_INCLUDE_DIR="$work/build/include" -DCMAKE_CXX_FLAGS="-I$work/sdk/include" \
    -DLINUXXR_UNITY_PLUGIN_DIR="$work/out" -DLINUXXR_BUILD_PROBE=OFF -DLINUXXR_BUILD_TESTS=OFF
cmake --build "$work/plugin" --target LinuxXR -j2
plugins=Assets/LinuxXR/Plugins/Linux/x86_64
cp "$work/out/libLinuxXR.so" "$plugins/"
cp -L "$work/build/src/loader/libopenxr_loader.so.1" .
cp libopenxr_loader.so.1 "$plugins/"
cp "$work"/force.{c,so} layer/
cp "$work/sdk/LICENSES/Apache-2.0.txt" LICENSE-Khronos
cp "$work/sdk/src/external/jsoncpp/LICENSE" LICENSE-jsoncpp
cp "$work/lx/LICENSE" LICENSE-LinuxXR
cp "$work/lx/THIRD_PARTY_NOTICES.md" "$work/lx/native/third_party/unity-xr-headers/LICENSE-Unity-Companion.md" .
