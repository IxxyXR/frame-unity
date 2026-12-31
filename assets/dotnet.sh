#!/bin/bash
set -eu
# Some headset sessions omit PATH. Export it for Bee's native child processes.
export PATH="/usr/bin:/bin${PATH:+:$PATH}"
unset LD_LIBRARY_PATH LD_PRELOAD
arm=${FRAME_UNITY_ARM:?}
case "${1:-}" in
    */ScriptCompilationBuildProgram.exe)
        exec "$arm/dotnet" "$@" ;;
    exec)
        case "${2:-}" in
            */Roslyn/bincore/csc.dll|*/Roslyn/bincore/VBCSCompiler.dll)
                compiler=${2##*/}
                shift 2
                export DOTNET_HOST_PATH="$arm/dotnet"
                exec "$arm/dotnet" exec "$arm/sdk/8.0.318/Roslyn/bincore/$compiler" "$@" ;;
        esac ;;
esac
# Keep x86-only helpers on Unity's own SDK, mounted before the override.
exec "$arm/original/dotnet" "$@"
