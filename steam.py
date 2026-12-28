"""Offline Steam shortcut editing. Preserve foreign entries byte for byte."""
import os
import shutil
import struct
import tempfile
import time
import zlib
from pathlib import Path

TITLE = "Unity Editor (Frame)"
ROOT = b"\x00shortcuts\x00"
END = b"\x08"


def running():
    for comm in Path("/proc").glob("[0-9]*/comm"):
        try:
            if comm.stat().st_uid == os.getuid() and comm.read_text().strip() in {
                "steam", "steamwebhelper", "steam.sh"
            }:
                return True
        except OSError:
            continue
    return False


def fields(data, pos, depth=0):
    if depth > 8:
        raise ValueError("Unexpected Steam data nesting")
    items = []
    while pos < len(data):
        start = pos
        kind = data[pos]
        pos += 1
        if kind == 8:
            return items, pos
        end = data.index(b"\0", pos)
        key = data[pos:end].lower()
        pos = end + 1
        if kind == 0:
            value, pos = fields(data, pos, depth + 1)
        elif kind == 1:
            end = data.index(b"\0", pos)
            value, pos = data[pos:end], end + 1
        elif kind in (2, 3, 7):
            end = pos + (8 if kind == 7 else 4)
            value, pos = data[pos:end], end
        else:
            raise ValueError("Unrecognized Steam field. No changes made.")
        items.append((key, value, data[start:pos]))
    raise ValueError("Truncated Steam shortcuts file")


def string(key, value):
    return b"\x01" + key.encode() + b"\0" + value.encode() + b"\0"


def integer(key, value):
    return b"\x02" + key.encode() + b"\0" + struct.pack("<I", value)


def modify(data, launcher, remove=False):
    if not data.startswith(ROOT):
        raise ValueError("Unrecognized Steam shortcuts file")
    entries, end = fields(data, len(ROOT))
    if end != len(data):
        raise ValueError("Unexpected trailing Steam data")
    exe = f'"{launcher}"'
    appid = zlib.crc32((exe + TITLE).encode()) | 0x80000000
    records = []
    for index, props, raw in entries:
        if not index.isdigit() or not isinstance(props, list):
            raise ValueError("Unsupported Steam shortcut record")
        values = {key: val for key, val, _ in props}
        if values.get(b"exe", b"").strip(b'"') == str(launcher).encode():
            if not remove:
                return data
            continue
        if not remove and (values.get(b"appname") == TITLE.encode() or
                           values.get(b"appid") == struct.pack("<I", appid)):
            raise ValueError("There is already a different shortcut with this name or ID")
        records.append(raw[raw.index(b"\0", 1)+1:])
    if remove and len(records) == len(entries):
        return data
    if not remove:
        records.append(b"".join([
            integer("appid", appid), string("AppName", TITLE), string("Exe", exe),
            string("StartDir", f'"{launcher.parent}"'), string("icon", str(launcher.parent / "assets/frame-unity.svg")),
            string("ShortcutPath", ""), string("LaunchOptions", ""),
            integer("IsHidden", 0), integer("AllowDesktopConfig", 1),
            integer("AllowOverlay", 1), integer("OpenVR", 0),
            b"\x00tags\0", END, END
        ]))
    return ROOT + b"".join(b"\0" + str(i).encode() + b"\0" + rec
                          for i, rec in enumerate(records)) + END


def change(path, launcher, remove=False):
    if running():
        raise RuntimeError("Use the Frame Control installer while Steam is running. Steam was left running.")
    if path.is_symlink():
        raise ValueError("Cannot safely edit a symlinked shortcuts file")
    old = path.read_bytes() if path.exists() else ROOT + END
    new = modify(old, launcher, remove)
    if new == old:
        return
    # Validate the result before committing and retain a recovery copy.
    if modify(new, launcher, remove) != new:
        raise ValueError("Shortcut verification failed")
    if path.exists():
        shutil.copy2(path, path.with_name(f"shortcuts.vdf.frame-backup-{time.time_ns()}"))
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(new)
        f.flush()
        os.fsync(f.fileno())
    try:
        if running() or (path.read_bytes() if path.exists() else ROOT + END) != old:
            raise RuntimeError("Steam started or its shortcuts changed. Retry after exiting Steam.")
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)
