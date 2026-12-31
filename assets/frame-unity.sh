#!/bin/bash
set -eu
# Some headset sessions omit PATH. Export it for Bee's native child processes.
export PATH="/usr/bin:/bin${PATH:+:$PATH}"
# Keep Steam's native overlay libraries out of the x86-64 Editor and its helpers.
if [[ -n ${SteamAppId:-} ]]; then
    unset LD_PRELOAD LD_LIBRARY_PATH VK_INSTANCE_LAYERS
fi
# Use conservative memory ordering for translated managed code.
export FEX_TSOENABLED=1 FEX_VECTORTSOENABLED=1 FEX_MEMCPYSETTSOENABLED=1
export DOTNET_TieredCompilation=0
cd -- "${FRAME_UNITY_ROOT:-$(dirname "$(readlink -f "$0")")}"
common="$HOME/.local/share/Steam/steamapps/common"
export FEX_ROOTFS=/usr/share/guestos/fex-mesa FEX_PORTABLE=1
export DISPLAY="${DISPLAY:-:1}"
XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export XDG_RUNTIME_DIR
export VK_DRIVER_FILES="$FEX_ROOTFS/usr/share/vulkan/icd.d/freedreno_icd.x86_64.json"
gtk=( "$common"/SteamLinuxRuntime_sniper/var/tmp-*/usr/lib/x86_64-linux-gnu/libgtk-3.so.0 )
test -f "${gtk[0]}" || { echo "Steam Linux Runtime sniper GTK libraries missing" >&2; exit 1; }
lib="$(dirname "${gtk[0]}")"
export FEX_ENV="LD_LIBRARY_PATH=/usr/lib:$lib:$lib/pulseaudio:$PWD/Editor"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/frame-unity"
mkdir -p "$cache"
export GDK_PIXBUF_MODULE_FILE="$cache/loaders.cache"
export XDG_DATA_DIRS="${lib%/lib/*}/share:/usr/local/share:/usr/share"
pix="$lib/gdk-pixbuf-2.0"
"$common/FEX-Emu/usr/bin/FEX" "$pix/gdk-pixbuf-query-loaders" "$pix"/2.10.0/loaders/*.so > "$GDK_PIXBUF_MODULE_FILE.$$.tmp"
grep -q libpixbufloader-png "$GDK_PIXBUF_MODULE_FILE.$$.tmp"
mv "$GDK_PIXBUF_MODULE_FILE.$$.tmp" "$GDK_PIXBUF_MODULE_FILE"
export GDK_BACKEND=x11
ulimit -c 0
target="$PWD/Editor/Unity"
if [[ ${1:-} == --cli ]]; then
    shift
    target="$PWD/hub/usr/lib/unityhub/unity"
    export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
elif [[ -n ${FRAME_UNITY_ARM:-} ]]; then
    arm=$FRAME_UNITY_ARM
    sdk=$PWD/Editor/Data/DotNetSdk
    test -f "$lib/libxml2.so.2" || { echo "Missing sniper libxml2" >&2; exit 1; }
    for alias in libxml2.so libxml2.so.16; do
        ln -sfnT "$lib/libxml2.so.2" "$arm/xml/$alias"
    done
    export FEX_ENV="LD_LIBRARY_PATH=$arm/xml:/usr/lib:$lib:$lib/pulseaudio:$PWD/Editor"
    export DOTNET_PROCESSOR_COUNT=1 BEE_BUILD_THREADS=2
    runner=$PWD/Editor/Data/Tools/BuildPipeline/Compilation/Unity.ILPP.Runner/Unity.ILPP.Runner
    exec bwrap --bind / / --dev-bind /dev /dev --proc /proc \
        --ro-bind "$arm/run-ilpp" "$runner" \
        --ro-bind "$sdk" "$arm/original" --ro-bind "$arm/dispatch" "$sdk/dotnet" \
        "$common/FEX-Emu/usr/bin/FEX" "$target" "$@"
fi
exec "$common/FEX-Emu/usr/bin/FEX" "$target" "$@"

