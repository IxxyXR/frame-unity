#!/usr/bin/env python3
"""Entry points for graphical installation, maintenance and launch."""
import argparse
import contextlib
import fcntl
import json
import os
import platform
import re
import selectors
import shutil
import subprocess as sp
import sys
import time
import urllib.parse
from pathlib import Path

import engine as e
import steam
import ui

WRAPPER = e.SRC / "assets/frame-unity.sh"
TERMS = "https://unity.com/legal/editor-terms-of-service/software"


def current(state):
    if not state.get("active"):
        raise ValueError("Run setup first.")
    return state["active"]


def command(record, *args):
    root = Path(record["root"])
    if not (root / "Editor/Unity").is_file():
        raise RuntimeError(f"Editor unavailable. Check the microSD mount.\n{root}")
    return ["bash", str(WRAPPER), *args], dict(os.environ, FRAME_UNITY_ROOT=str(root))


def cli(record, *args):
    cmd, env = command(record, "--cli", *args)
    result = sp.run(cmd, env=env, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=120)
    if result.returncode:
        raise RuntimeError("Unity CLI failed. Check sign-in, internet access and the system keyring.\n" +
                           result.stdout[-450:])
    return result.stdout


def signin(record):
    cmd, env = command(record, "--cli", "auth", "login")
    # Read only the Unity-provided link. Never write the sign-in output to disk.
    with sp.Popen(cmd, env=env, stdout=sp.PIPE, stderr=sp.STDOUT) as proc:
        try:
            shown = False
            pending = b""
            deadline = time.monotonic() + 300
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout, selectors.EVENT_READ)
                while proc.poll() is None:
                    if time.monotonic() > deadline:
                        raise RuntimeError("Sign-in timed out. Retry from Setup → Licensing.")
                    if not sel.select(1):
                        continue
                    chunk = os.read(proc.stdout.fileno(), 8192)
                    if not chunk:
                        break
                    pending = (pending + chunk)[-32768:]
                    lines = pending.split(b"\n")
                    pending = lines.pop()
                    for raw in lines:
                        url = raw.decode(errors="ignore").strip()
                        if shown or not url.startswith("https://"):
                            continue
                        if urllib.parse.urlsplit(url).netloc not in ("services.api.unity.com", "id.unity.com"):
                            continue
                        shown = True
                        action = ui.select("Complete sign-in in your browser. Keep this session open.", [
                            ("browser", "Open the Unity sign-in page"),
                            ("wait", "My browser is already open"),
                            ("link", "Show private link for another device")])
                        if action == "browser":
                            sp.Popen(["xdg-open", url], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
                        elif action == "link":
                            ui.entry("Private sign-in link. Use only in your own browser.", url)
                        deadline = time.monotonic() + 300
            if proc.wait(timeout=10):
                raise RuntimeError("Sign-in did not complete. Retry from Setup → Licensing.")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except sp.TimeoutExpired:
                    proc.kill()
    ui.message("Unity sign-in completed.")


def license_menu(record):
    while True:
        action = ui.select("Unity licensing", [("login", "Sign in through browser"),
            ("status", "Check activation"), ("terms", "Read Unity Editor terms"),
            ("activate", "Activate Unity Personal"), ("done", "Continue")])
        if action == "done":
            return
        if action == "login":
            signin(record)
        elif action == "status":
            ui.message(cli(record, "license") or "No active license reported.")
        elif action == "terms":
            sp.Popen(["xdg-open", TERMS])
        elif action == "activate" and ui.ask(
                "Only proceed if eligible for Unity Personal. Do you agree to the Unity Editor Software Terms "
                "and authorize Personal activation on this headset?\n\n" + TERMS):
            with ui.busy() as progress:
                progress("Activating Unity Personal…")
                cli(record, "license", "activate", "--personal", "--accept-eula")
            ui.message(cli(record, "license"))


def profiles():
    return sorted(p / "config" for p in (e.COMMON.parents[1] / "userdata").glob("*")
                  if p.name.isdecimal() and p.name != "0" and (p / "config").is_dir())


def shortcut(state, remove=False):
    choices = [(p, "Steam profile " + p.parent.name) for p in profiles()]
    if not choices:
        raise ValueError("No local Steam profiles found. Sign in to Steam first.")
    directory = choices[0][0] if len(choices) == 1 else ui.select("Choose Steam profile", choices)
    verb = "Remove" if remove else "Add"
    if not ui.ask(f"{verb} Unity Editor (Frame) for Steam profile {directory.parent.name}?\n"
                  "Exit Steam first. An existing shortcuts file will be backed up."):
        return
    steam.change(directory / "shortcuts.vdf", e.APP / "steam-launch", remove)
    accounts = set(state.get("steam", []))
    (accounts.discard if remove else accounts.add)(str(directory))
    state["steam"] = sorted(accounts)
    e.save(state)
    ui.message("Shortcut updated. Start Steam again to see the change.")


def register(state, record):
    old = state.get("active")
    versions = state.setdefault("editors", [])
    for saved in versions:
        if saved["root"] == record["root"]:
            record = saved
            break
    else:
        versions.append(record)
    state["active"] = record
    if not old:
        suggested = Path(record["root"]) / "FrameMinimal"
        if e.project(suggested):
            state["recent"] = [str(suggested.resolve())]
    e.integrate()
    e.save(state)


def setup(state):
    if sys.platform != "linux" or platform.machine() not in ("aarch64", "arm64"):
        raise RuntimeError("Run this installer on the ARM64 Steam Frame.")
    if sys.version_info < (3, 12):
        raise RuntimeError("Python 3.12 or later is required.")
    missing = e.check_runtime()
    if missing:
        raise RuntimeError("Missing prerequisites\n" + "\n".join(missing) +
                           "\nInstall FEX and Steam Linux Runtime 3 (sniper) in Steam, then initialize the runtime.")
    known = [p for p in Path("/run/media").glob("*/*/unity-linux-test-6000.6")
             if (p / "Editor/Unity").is_file()]
    choice = ui.select("Choose an Editor. Existing projects and licenses stay in place.",
        [(p, "Reuse " + str(p)) for p in known] +
        [("new", "Download from Unity"), ("adopt", "Locate existing Editor and Hub folder")])
    if choice == "new":
        version = ui.entry("Exact Linux Editor version. Other versions are experimental.", e.DEFAULT)
        base = ui.directory("Select storage for Editor files. Allow about 20 GiB.")
        if not ui.ask(f"Download Unity {version} and Hub 4.0.4 into a new folder under\n{base}?\n"
                      "The launcher will reuse the last selected project."):
            return
        with ui.busy() as progress:
            progress("Checking release and free space…")
            record = e.install(base, version, progress)
    else:
        root = ui.directory("Select the folder containing Editor and hub") if choice == "adopt" else choice
        if not ui.ask(f"Run the Editor and CLI from this trusted installation and set up the launcher?\n{root}"):
            return
        record = {"root": str(root.resolve()), "version": e.probe(root)}
    register(state, record)
    ui.message("Setup complete. Use Licensing for a new install, then open or create a project. "
               "The Steam launcher reopens your last selected project.")
    manage(state)


def choose_project(state):
    recent = [Path(p) for p in state.get("recent", []) if e.project(Path(p))]
    choice = ui.select("Open a trusted project or create a minimal project",
                       [(p, str(p)) for p in recent] +
                       [("browse", "Browse for a project…"), ("new", "Create minimal project…")])
    if choice == "browse":
        return ui.directory("Select the folder containing Assets and ProjectSettings")
    if choice == "new":
        base = ui.directory("Choose a parent folder for the project")
        name = ui.entry("New project name", "FrameMinimal")
        if not name or name in (".", "..") or "/" in name:
            raise ValueError("Enter a single folder name.")
        dest = base / name
        if any(dest.is_relative_to(Path(x["root"])) for x in state["editors"] if x.get("owner")):
            raise ValueError("Choose a project folder outside the managed Editor installation.")
        return e.minimal(dest, current(state)["version"])
    return choice


def owns_window(pid, launcher):
    # bubblewrap stays alive as the parent of the Editor.
    while pid > 1:
        if pid == launcher:
            return True
        try:
            status = Path(f"/proc/{pid}/status").read_text()
            pid = int(re.search(r"^PPid:\s*(\d+)", status, re.M)[1])
        except (OSError, TypeError):
            return False
    return False


def watch_dialogs(proc):
    if not (e.DATA / "unity-dialogs").exists():
        return
    for _ in range(180):
        if proc.poll() is not None:
            return
        listing = sp.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True)
        for win in re.findall(r'^\s*(0x[\da-f]+) "Unity - .*? - Unity [0-9]', listing.stdout, re.M):
            info = sp.run(["xprop", "-id", win, "_NET_WM_PID"], capture_output=True, text=True)
            pid = re.search(r"= (\d+)\s*$", info.stdout)
            if pid and owns_window(int(pid[1]), proc.pid):
                return sp.Popen([str(e.DATA / "unity-dialogs"), win])
        time.sleep(1)


def launch(state, folder=None):
    rec = current(state)
    folder = (folder or choose_project(state)).resolve()
    if not e.project(folder):
        raise ValueError("Missing Assets or ProjectSettings/ProjectVersion.txt. Check the project mount.")
    settings = (folder / "ProjectSettings/ProjectVersion.txt").read_text()
    version = re.search(r"^m_EditorVersion:\s*(\S+)", settings, re.M)
    if not version or version[1] != rec["version"]:
        if not ui.ask(f"This project may use a different version. Opening with {rec['version']} may "
                      "upgrade or change it. Have you backed it up and want to proceed?"):
            return
    log = e.DATA / "Editor.log"
    args, env = command(rec, "-force-vulkan", "--burst-disable-compilation",
                        "-job-worker-count", "2", "-projectPath", str(folder), "-logFile", str(log))
    env.pop("FRAME_UNITY_ARM", None)
    if rec.get("arm_build"):
        env["FRAME_UNITY_ARM"] = e.prepare_arm(rec, print)
    e.remember(state, folder)
    with (e.DATA / "startup.log").open("w") as out:
        proc = sp.Popen(args, env=env, stdout=out, stderr=sp.STDOUT)
        helper = None
        if state.get("dialogs"):
            with contextlib.suppress(OSError):
                helper = watch_dialogs(proc)
        status = proc.wait()
        if helper and helper.poll() is None:
            helper.terminate()
            helper.wait()
    if status == 198:
        raise RuntimeError("Unity needs activation. Open Unity Editor Setup (Frame) → Licensing.")
    if status:
        raise RuntimeError(f"Unity exited with code {status}. Check Editor.log and startup.log in {e.DATA}.")


def toggle(state):
    if not state.get("dialogs"):
        for tool in ("gcc", "xprop", "xwininfo"):
            if not shutil.which(tool):
                raise RuntimeError("Dialog helper requires " + tool)
        sp.run(["gcc", "-O2", str(e.SRC / "assets/unity-dialogs.c"), "-lX11",
                "-o", str(e.DATA / "unity-dialogs")], check=True)
    state["dialogs"] = not state.get("dialogs")
    e.save(state)
    ui.message("Changed for the next launch. The helper only targets matching X11 dialogs.")


def uninstall(state):
    if not ui.ask("Remove launcher files and registered shortcuts? Projects, credentials, logs and "
                  "externally installed Editors will be preserved. Exit Steam first if linked."):
        return False
    for directory in state.get("steam", []):
        if Path(directory) in profiles():
            steam.change(Path(directory) / "shortcuts.vdf", e.APP / "steam-launch", True)
        else:
            raise RuntimeError("A linked Steam profile is missing. Restore the profile before uninstalling.")
    for rec in state["editors"]:
        if e.managed(rec):
            folder = Path(rec["root"])
            if any(folder.rglob("ProjectVersion.txt")):
                ui.message(f"Preserving a folder containing possible projects\n{folder}")
            elif shutil.which("gio") and ui.ask(f"Move this installer-managed Editor to Trash?\n{folder}\n"
                                                "Decline to keep the installation."):
                sp.run(["gio", "trash", str(folder)], check=True)
    for action in ("launch", "manage"):
        file = e.APPLICATIONS / ("frame-unity-" + action + ".desktop")
        if file.is_file() and "X-Frame-Unity=true" in file.read_text().splitlines():
            file.unlink()
    for name in (*e.PACK, "steam-launch", "steam-setup"):
        (e.APP / name).unlink(missing_ok=True)
    (e.DATA / "unity-dialogs").unlink(missing_ok=True)
    e.STATE.unlink()
    ui.message("Launcher removed. Projects and Unity account data were left in place.")
    return True


def manage(state):
    while True:
        rec = current(state)
        action = ui.select("Unity " + rec["version"] + "  ·  " + rec["root"], [
            ("launch", "Open or create a project"), ("license", "Licensing"),
            *([("add", "Add offline Steam shortcut"), ("remove", "Remove offline Steam shortcut")] if not os.getenv("SteamAppId") else []),
            ("update", "Install another version or reinstall"), ("switch", "Switch Editor"),
            ("repair", "Check runtime and repair launchers"), ("logs", "Show logs"),
            ("arm", ("Disable" if rec.get("arm_build") else "Enable") + " experimental ARM64 compilation and XML fix"),
            ("dialog", ("Disable" if state.get("dialogs") else "Enable") + " experimental dialog helper"),
            ("uninstall", "Uninstall"), ("close", "Close")])
        try:
            if action == "close":
                return
            if action == "launch":
                return launch(state)
            if action == "license":
                license_menu(rec)
            elif action in ("add", "remove"):
                shortcut(state, action == "remove")
            elif action == "update":
                return setup(state)
            elif action == "switch":
                state["active"] = ui.select("Select installation", [(r, r["version"] + " · " + r["root"]) for r in state["editors"]])
                e.save(state)
            elif action == "repair":
                missing = e.check_runtime()
                if missing:
                    raise RuntimeError("Missing prerequisites\n" + "\n".join(missing))
                version = e.probe(Path(rec["root"]))
                e.integrate()
                ui.message("Launchers refreshed. Editor and CLI checks passed for " + version)
            elif action == "logs":
                sp.Popen(["xdg-open", str(e.DATA)])
            elif action == "arm":
                enable = not rec.get("arm_build")
                if enable:
                    if not ui.ask("Download Microsoft .NET and Roslyn for ARM64 (about 250 MB)? "
                                  "This also changes the XML library used by the Editor. "
                                  "Experimental. Other importers may fail."):
                        continue
                    with ui.busy() as progress:
                        e.prepare_arm(rec, progress)
                rec["arm_build"] = enable
                for item in state.get("editors", []):
                    if item["root"] == rec["root"]:
                        item["arm_build"] = enable
                e.save(state)
                ui.message("Changed for the next launch of this Editor.")
            elif action == "dialog":
                toggle(state)
            elif action == "uninstall" and uninstall(state):
                return
        except ui.Cancel:
            continue
        except Exception as exc:
            ui.message(str(exc), True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["setup", "manage", "launch", "last", "doctor", "install", "adopt"])
    parser.add_argument("--version", default=e.DEFAULT)
    parser.add_argument("--path", type=Path)
    args = parser.parse_args()
    if args.action == "doctor":
        print(json.dumps({"architecture": platform.machine(), "python": sys.version.split()[0],
                          "missing": e.check_runtime(), "display": bool(os.getenv("DISPLAY")),
                          "graphical_mode": shutil.which("kdialog") or shutil.which("zenity")}, indent=2))
        return
    os.umask(0o077)
    e.DATA.mkdir(parents=True, exist_ok=True)
    with (e.DATA / "session.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another setup or Editor session is active. Return to its window.")
        state = e.load()
        if args.action in ("install", "adopt"):
            if not args.path:
                parser.error("--path is required")
            root = args.path.resolve()
            if args.action == "install":
                record = e.install(root, args.version, print)
            else:
                record = {"root": str(root), "version": e.probe(root)}
            register(state, record)
        elif args.action == "setup" or not state:
            setup(state)
        elif args.action == "manage":
            manage(state)
        else:
            recent = state.get("recent", [])
            path = args.path or (Path(recent[0]) if args.action == "last" and recent else None)
            launch(state, path)


if __name__ == "__main__":
    try:
        main()
    except ui.Cancel:
        pass
    except Exception as exc:
        if len(sys.argv)>1 and sys.argv[1] in ("install", "adopt", "doctor"):
            print(exc, file=sys.stderr)
        else:
            ui.message(str(exc), True)
        sys.exit(1)
