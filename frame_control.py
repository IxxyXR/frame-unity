"""Register launchers through an existing Frame Control session on macOS."""
import argparse
import io
import json
import os
import shlex
import subprocess as sp
import sys
import zipfile
from pathlib import Path

from engine import SRC, PACK

HELPER = Path("/Applications/Frame Control.app/Contents/Resources/frame/android/steam_shortcuts.py")
ENTRIES = {"steam-launch": "Unity Editor (Frame)", "steam-setup": "Unity Editor Setup (Frame)"}


def connection():
    sockets = []
    for path in Path("/tmp").glob("frame-ui-*"):
        if path.is_socket() and path.stat().st_uid == os.getuid():
            check = sp.run(["ssh", "-S", str(path), "-O", "check", "frame"], capture_output=True)
            if check.returncode == 0:
                sockets.append(path)
    if len(sockets) != 1:
        raise RuntimeError("Connect one headset in Frame Control and retry.")
    return ["ssh", "-S", str(sockets[0]), "-o", "BatchMode=yes", "-o", "ProxyCommand=false", "frame"]


def payload():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
        for name in PACK:
            z.writestr(name, (SRC / name).read_bytes())
    return data.getvalue()


def match(entries, name, exe):
    matches = [x for x in entries if (x.get("exe") or "").strip('"') == exe]
    if len(matches) > 1 or (not matches and any(x["name"] == name for x in entries)):
        raise RuntimeError("Conflicting Steam shortcuts for " + name + ". Review in Steam first.")
    return matches[0] if matches else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--remove", action="store_true", help="Remove only the two matching Steam shortcuts")
    group.add_argument("--verify", action="store_true", help="Check Steam entries without changes")
    args = parser.parse_args()
    ssh = connection()
    tool = HELPER.read_bytes()

    def remote(cmd, data=None):
        return sp.check_output([*ssh, cmd], input=data, timeout=100).decode().strip()


    def shortcuts(*arguments):
        return remote(shlex.join(["python3", "-", *arguments]), tool)

    base = remote('test "$(uname -m)" = aarch64 && printf "%s" "$HOME/.local/share/frame-unity/app"')
    entries = json.loads(shortcuts("list"))
    for filename, title in ENTRIES.items():
        match(entries, title, base + "/" + filename)
    if not args.remove and not args.verify:
        remote("""set -eu
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cd "$stage"
cat > install.zip
python3 -m zipfile -e install.zip .
python3 -c 'import engine; engine.integrate()'
""", payload())
    for filename, title in ENTRIES.items():
        exe = base + "/" + filename
        item = match(entries, title, exe)
        if not args.verify:
            if args.remove and item:
                shortcuts("remove", str(int(item["appid"])))
            elif not args.remove and not item:
                shortcuts("add", title, exe, base, base + "/assets/frame-unity.svg")
    after = json.loads(shortcuts("list"))
    for filename, title in ENTRIES.items():
        item = match(after, title, base + "/" + filename)
        if bool(item) == args.remove:
            raise RuntimeError("Could not verify " + title)
        print(title, "removed" if args.remove else "registered")
    if not args.remove:
        print("Open Unity Editor Setup (Frame) in the headset's Steam library to install or select a project.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, sp.SubprocessError) as error:
        sys.exit("Frame Control installation failed. " + str(error))
