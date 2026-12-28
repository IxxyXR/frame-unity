#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
exec python3 frame_control.py
