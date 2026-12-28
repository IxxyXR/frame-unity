"""Build the end-user zip from a fixed list, never from the user's files."""
import hashlib
import sys
import zipfile
from pathlib import Path

from engine import SRC, PACK

FILES = (*PACK, "Install via Frame Control.command", "frame_control.py", "Install Unity Editor.desktop", "install.sh", "package.py",
         "tests/test_installer.py", ".gitignore", ".github/workflows/test.yml")


def build(target):
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for item in sorted(FILES):
            info = zipfile.ZipInfo("frame-unity/" + item, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            executable = item.endswith((".desktop", ".sh", ".command"))
            info.external_attr = (0o100755 if executable else 0o100644) << 16
            bundle.writestr(info, (SRC / item).read_bytes())
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix(".zip.sha256").write_text(f"{digest}  {target.name}\n")
    print(f"{target.name}  SHA256 {digest}")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv)>1 else "frame-unity.zip"))
