#!/bin/bash
set -eu
cd "$(dirname "$0")"
d=$PWD
data="$HOME/.local/share/frame-unity"
project="$HOME/Unity Projects/Frame VR Starter"
export DISPLAY="${DISPLAY:-:1}" PATH="/usr/bin:/bin:$PATH"
export XDG_RUNTIME_DIR
XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
fail() {
    echo "$1" >&2
    notify-send "Frame VR Starter" "$1" || true
    exit 1
}
exec 9>>"$data/session.lock"
flock -n 9 || fail "Close the other Unity session first."
if pgrep -x 'Unity Main Thre' >/dev/null; then fail "Close the other Editor first."; fi
test -f "$project/ProjectSettings/ProjectVersion.txt" || fail "Missing project at $project"
FRAME_UNITY_ROOT=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["active"]["root"])' "$data/settings.json")
export FRAME_UNITY_ROOT FRAME_UNITY_ARM="$data/arm-8.0.21-roslyn-8.0.318"
if [[ -n ${SteamAppId:-} ]]; then unset LD_PRELOAD LD_LIBRARY_PATH SteamAppId; fi
export DISABLE_VULKAN_FDM_INJECTION_LAYER=1 XR_RUNTIME_JSON=/opt/steamvr/steamxr_linux64.json
export LINUXXR_RUNTIME="$XR_RUNTIME_JSON" LINUXXR_OPENXR_LOADER="$d/libopenxr_loader.so.1"
export VK_ADD_LAYER_PATH="$d/layer" VK_INSTANCE_LAYERS=VK_LAYER_LOCAL_timeline
settings="$project/Library/LinuxXR/settings.txt"
mkdir -p "$(dirname "$settings")"
if [[ ! -e "$settings" ]]; then
    printf '%s\n' "runtime=$XR_RUNTIME_JSON" origin=device singlePass=0 mirrorMode=0 renderScale=0.65 verboseLog=1 >"$settings"
fi
exec bash "$data/app/assets/frame-unity.sh" -projectPath "$project" -force-vulkan \
    -disableManagedDebugger -disable-assembly-updater -job-worker-count 1 \
    -import-worker-count 0 --burst-disable-compilation -logFile "$d/Editor.log"
