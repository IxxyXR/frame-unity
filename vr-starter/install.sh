#!/bin/bash
set -eu
cd "$(dirname "$0")"
data="$HOME/.local/share/frame-unity"
dest="$HOME/.local/share/frame-unity-urp"
project="$HOME/Unity Projects/Frame VR Starter"
menu="$HOME/.local/share/applications/frame-unity-urp.desktop"
if [[ -e "$dest" || -e "$menu" || -e "$project" ]]; then
    echo 'Starter already present. Existing files have been left alone.' >&2
    exit 1
fi
root=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["active"]["root"])' "$data/settings.json")
template="$root/Editor/Data/Resources/PackageManager/ProjectTemplates/com.unity.template.urp-blank-17.2.1.tgz"
for file in "$template" "$data/app/assets/frame-unity.sh" "$data/arm-8.0.21-roslyn-8.0.318/dispatch" /opt/steamvr/steamxr_linux64.json layer/force.so libopenxr_loader.so.1 Assets/LinuxXR/Plugins/Linux/x86_64/libLinuxXR.so; do
    test -f "$file" || { echo "Missing $file" >&2; exit 1; }
done
sha256sum -c SHA256SUMS
mkdir -p "$(dirname "$menu")"
stage=$(mktemp -d "$HOME/.local/share/frame-urp.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
cp -R launch.sh layer libopenxr_loader.so.1 LICENSE* THIRD_PARTY_NOTICES.md LinuxXR-source.tar.gz build-native.sh "$stage/"
chmod +x "$stage/launch.sh"
python3 create.py "$template" "$project"
mv -T "$stage" "$dest"
trap - EXIT
cat > "$menu" <<EOF
[Desktop Entry]
Type=Application
Name=Unity – Frame VR Starter
Comment=Open the empty URP project with SteamVR support
Exec="$dest/launch.sh"
Icon=applications-development
Categories=Development;Graphics;
Terminal=false
EOF
echo "Created $project and $menu"
