#!/bin/bash
set -eu
unset LD_LIBRARY_PATH LD_PRELOAD
arm=${FRAME_UNITY_ARM:?}
exec "$arm/dotnet" "$arm/ilpp-6000.6.0f1/Unity.ILPP.Runner.dll" "$@"
