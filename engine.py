"""Filesystem and release operations shared by setup and the launcher."""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess as sp
import tarfile
import tempfile
import urllib.parse
import uuid
from pathlib import Path

SRC = Path(__file__).resolve().parent
HOME = Path.home()
DATA = HOME / ".local/share/frame-unity"
APP = DATA / "app"
STATE = DATA / "settings.json"
APPLICATIONS = HOME / ".local/share/applications"
COMMON = HOME / ".local/share/Steam/steamapps/common"
MESA = Path("/usr/share/guestos/fex-mesa")
DEFAULT = "6000.6.0f1"
VERSION = re.compile(r"[0-9]{4}\.\d+\.\d+f\d+")
API = "https://services.api.unity.com/unity/editor/release/v1/releases"
HUB = "https://hub.unity3d.com/linux/repos/deb/pool/main/u/unity/unityhub_amd64/UnityHubSetup-4.0.4-amd64.deb"
SHA = "83e7ecf87b628e1dccab1e3f09090ef0d7dd777d705f61ff8430e57189d24009"
PACK = ("app.py", "engine.py", "steam.py", "ui.py", "LICENSE", "README.md",
        "assets/frame-unity.svg", "assets/frame-unity.sh", "assets/unity-dialogs.c")
MARK = ".frame-unity-owner"


def atomic(path, content, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        tmp.write(content)
        os.fchmod(tmp.fileno(), mode)
    os.replace(tmp.name, path)


def save(state):
    atomic(STATE, json.dumps(state, indent=2) + "\n")


def load():
    return json.loads(STATE.read_text()) if STATE.is_file() else {}


def release(version, response=None):
    if not VERSION.fullmatch(version):
        raise ValueError("Enter an exact final release, for example " + DEFAULT)
    if response is None:
        response = json.loads(sp.check_output(["curl", "-fsS", "--max-time", "30",
            API + "?platform=LINUX&version=" + version]))
    for r in response["results"]:
        if r["version"] != version:
            continue
        for item in r["downloads"]:
            url = urllib.parse.urlsplit(item["url"])
            if (item["platform"] == "LINUX" and item["architecture"] == "X86_64"
                    and url.scheme == "https" and url.netloc == "download.unity3d.com"
                    and url.path.endswith(".tar.xz")):
                alg, check = item["integrity"].split("-", 1)
                if alg not in ("md5", "sha256", "sha384", "sha512"):
                    raise ValueError("Unsupported release checksum")
                return (item["url"], alg, base64.b64decode(check, validate=True).hex(),
                        int(item["downloadSize"]["value"]), int(item["installedSize"]["value"]))
    raise ValueError("No matching official Linux x86-64 Editor archive was found.")


def verified(path, algorithm, digest):
    with path.open("rb") as f:
        return hashlib.file_digest(f, algorithm).hexdigest() == digest


def fetch(url, path, alg, digest, size=0):
    if path.is_symlink():
        raise RuntimeError("Unexpected symlink in download folder")
    if not path.exists() or not verified(path, alg, digest):
        if size and path.exists() and path.stat().st_size >= size:
            path.unlink()
        sp.run(["curl", "--proto", "=https", "--proto-redir", "=https", "--retry", "3",
                "-fsSL", "--connect-timeout", "25", "--speed-limit", "1024",
                "--speed-time", "90", "-C", "-", "-o", str(path), url], check=True)
        if not verified(path, alg, digest):
            path.unlink()
            raise RuntimeError("Checksum mismatch. Download discarded. Retry setup.")


def check_runtime():
    missing = [s for s in ("curl", "bsdtar", "bash") if not shutil.which(s)]
    for p in [COMMON / "FEX-Emu/usr/bin/FEX", MESA / "usr/share/vulkan/icd.d/freedreno_icd.x86_64.json"]:
        if not p.is_file():
            missing.append(str(p))
    if not list(COMMON.glob("SteamLinuxRuntime_sniper/var/tmp-*/usr/lib/x86_64-linux-gnu/libgtk-3.so.0")):
        missing.append("Steam Linux Runtime 3 (sniper) extracted GTK libraries")
    return missing


def probe(root):
    for path, flag in [("Editor/Unity", []), ("hub/usr/lib/unityhub/unity", ["--cli"])]:
        if not (root / path).is_file() or not os.access(root / path, os.X_OK):
            raise ValueError("Missing or non-executable " + str(root / path))
        args = ["bash", str(SRC / "assets/frame-unity.sh"), *flag,
                "--version" if flag else "-version"]
        result = sp.run(args, env=dict(os.environ, FRAME_UNITY_ROOT=str(root)),
                        stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=90)
        if result.returncode:
            raise RuntimeError("Editor or CLI startup check failed.\n" + result.stdout[-600:])
        if not flag:
            version = next((s for s in result.stdout.splitlines() if VERSION.fullmatch(s)), "")
            if not version:
                raise RuntimeError("Could not verify the Editor version.")
    return version


def install(base, version, progress, test=probe):
    url, alg, digest, size, unpacked = release(version)
    base = base.resolve()
    if not base.is_dir():
        raise ValueError("Select an existing, mounted installation folder")
    cache = base / ".frame-unity-downloads"
    if cache.is_symlink():
        raise ValueError("Unexpected download location")
    cache.mkdir(mode=0o700, exist_ok=True)
    archive = cache / (version + ".tar.xz")
    deb = cache / "hub-4.0.4.deb"
    needed = size + unpacked + 3 * 1024**3
    if archive.exists():
        needed -= min(archive.stat().st_size, size)
    if shutil.disk_usage(base).free < needed:
        raise RuntimeError(f"Allow at least {needed / 1024**3:.1f} GiB free on this volume.")
    progress("Downloading and checking the Linux Editor (about 4 GB)…")
    fetch(url, archive, alg, digest, size)
    progress("Checking the official Unity Hub package…")
    fetch(HUB, deb, "sha256", SHA)
    token = uuid.uuid4().hex
    final = base / ("Frame-Unity-" + version + "-" + token[:8])
    with tempfile.TemporaryDirectory(prefix=".frame-stage-", dir=base) as folder:
        stage = Path(folder)
        progress("Extracting the Editor. This can take several minutes…")
        with tarfile.open(archive, "r:xz") as tar:
            tar.extractall(stage, filter="data")
        hub = stage / "hub"
        hub.mkdir()
        with sp.Popen(["bsdtar", "-xOf", str(deb), "data.tar*"], stdout=sp.PIPE) as ar:
            sp.run(["bsdtar", "-xf", "-", "-C", str(hub)], stdin=ar.stdout, check=True)
            if ar.wait():
                raise RuntimeError("Could not read Hub package")
        progress("Testing FEX, Unity and the licensing CLI…")
        if test(stage) != version:
            raise RuntimeError("The extracted version differs from the selected version")
        (stage / MARK).write_text(token)
        stage.rename(final)
    archive.unlink(missing_ok=True)
    deb.unlink(missing_ok=True)
    return {"root": str(final), "version": version, "owner": token}


def project(folder):
    return (folder / "Assets").is_dir() and (folder / "ProjectSettings/ProjectVersion.txt").is_file()


def minimal(folder, version):
    if not VERSION.fullmatch(version):
        raise ValueError("Invalid Editor version")
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("Assets", "Packages", "ProjectSettings"):
        (folder / name).mkdir()
    (folder / "Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (folder / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: " + version + "\n")
    return folder


def remember(state, folder):
    name = str(folder.resolve())
    state["recent"] = [name] + [s for s in state.get("recent", []) if s != name][:9]
    save(state)


def desktop(action, label):
    # Pass the home directory through the shell environment, never insert a project path.
    entry = APPLICATIONS / ("frame-unity-" + action + ".desktop")
    if entry.exists() and "X-Frame-Unity=true" not in entry.read_text().splitlines():
        raise FileExistsError(f"Unmanaged shortcut at {entry}")
    text = f"""[Desktop Entry]
Type=Application
Name={label}
Icon={APP}/assets/frame-unity.svg
Exec=/usr/bin/python3 -c "import os,sys; os.execl(sys.executable,sys.executable,os.path.expanduser('~/.local/share/frame-unity/app/app.py'),'{action}')"
Terminal=false
Categories=Development;
X-Frame-Unity=true
"""
    atomic(entry, text, 0o755)


def integrate():
    if SRC != APP:
        for name in PACK:
            source = SRC / name
            atomic(APP / name, source.read_text(), 0o755 if name.endswith(".sh") else 0o644)
    for filename, action in (("steam-launch", "last"), ("steam-setup", "manage")):
        script = ('#!/bin/bash\nunset LD_PRELOAD LD_LIBRARY_PATH VK_INSTANCE_LAYERS\n'
                  'exec /usr/bin/python3 "$HOME/.local/share/frame-unity/app/app.py" ' + action + '\n')
        atomic(APP / filename, script, 0o755)
    desktop("launch", "Unity Editor (Frame)")
    desktop("manage", "Unity Editor Setup (Frame)")


def managed(record):
    root = Path(record["root"])
    marker = root / MARK
    token = record.get("owner", "")
    return bool(re.fullmatch("[a-f0-9]{32}", token) and not root.is_symlink()
                and root.name == f"Frame-Unity-{record['version']}-{token[:8]}"
                and marker.is_file() and not marker.is_symlink() and marker.read_text() == token)
