#!/bin/bash
set -eu
template="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
cd "$(dirname "$0")"
HOME=$(mktemp -d)
export HOME
trap 'rm -rf -- "$HOME"' EXIT
data="$HOME/.local/share/frame-unity"
pm="$HOME/editor/Editor/Data/Resources/PackageManager/ProjectTemplates"
mkdir -p "$pm" "$data/app/assets" "$data/arm-8.0.21-roslyn-8.0.318" "$HOME/opt/steamvr"
cp "$template" "$pm/"
cp -R Assets layer create.py launch.sh build-native.sh libopenxr_loader.so.1 LICENSE* \
    LinuxXR-source.tar.gz THIRD_PARTY_NOTICES.md SHA256SUMS "$HOME/"
touch "$data/arm-8.0.21-roslyn-8.0.318/dispatch" "$data/app/assets/frame-unity.sh" "$HOME/opt/steamvr/steamxr_linux64.json"
printf '{"active":{"root":"%s/editor"}}' "$HOME" >"$data/settings.json"
# Expand HOME when the isolated installer runs.
# shellcheck disable=SC2016
sed -e 's| /opt/steamvr| "$HOME"/opt/steamvr|' -e 's/mv -T/mv/' install.sh >"$HOME/install.sh"
bash "$HOME/install.sh"
project="$HOME/Unity Projects/Frame VR Starter"
test -x "$HOME/.local/share/frame-unity-urp/launch.sh"
grep -F "Exec=\"$HOME/.local/share/frame-unity-urp/launch.sh\"" "$HOME/.local/share/applications/frame-unity-urp.desktop"
grep -F 'templateDefaultScene: Assets/Scenes/Empty.unity' "$project/ProjectSettings/ProjectSettings.asset"
test "$(grep -c '^GameObject:' "$project/Assets/Scenes/Empty.unity")" = 1
plugins=Assets/LinuxXR/Plugins/Linux/x86_64
cmp "$plugins/libLinuxXR.so" "$project/$plugins/libLinuxXR.so"
cmp libopenxr_loader.so.1 "$project/$plugins/libopenxr_loader.so.1"
cmp layer/force.so "$HOME/.local/share/frame-unity-urp/layer/force.so"
touch "$project/keep"
if bash "$HOME/install.sh"; then exit 1; fi
test -f "$project/keep"
if python3 create.py "$template" "$project" 2>"$HOME/error"; then exit 1; fi
grep -q FileExistsError "$HOME/error"
test -f "$project/keep"
echo "Installer checks passed"
