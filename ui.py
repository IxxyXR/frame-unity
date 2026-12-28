"""Native Qt dialogs on Plasma, with Zenity fallback on minimal desktops."""
import contextlib
import os
import shutil
import subprocess as sp
import sys
from pathlib import Path

TITLE = "Unity Editor for Steam Frame"


class Cancel(Exception):
    pass


def call(kde, zen, optional=False):
    if shutil.which("kdialog"):
        cmd = ["kdialog", "--title", TITLE, *kde]
    elif shutil.which("zenity"):
        cmd = ["zenity", "--title", TITLE, "--width=540", *zen]
    else:
        raise RuntimeError("Install KDialog or Zenity to use graphical setup.")
    result = sp.run(cmd, stdout=sp.PIPE, text=True)
    if result.returncode:
        if optional:
            return None
        raise Cancel()
    return result.stdout.rstrip("\n")


def message(text, error=False):
    if not (shutil.which("kdialog") or shutil.which("zenity")):
        print(text, file=sys.stderr)
        if shutil.which("xmessage"):
            sp.run(["xmessage", "-center", text])
        return
    call(["--error" if error else "--msgbox", text],
         ["--error" if error else "--info", "--no-markup", "--text", text], True)


def ask(text):
    return call(["--yesno", text], ["--question", "--no-markup", "--text", text], True) is not None


def select(label, pairs):
    if not pairs:
        raise ValueError("There are no available choices.")
    rows = [v for i, (_, name) in enumerate(pairs) for v in (str(i), name)]
    answer = call(["--menu", label, *rows],
                  ["--list", "--height=430", "--text", label, "--column=ID", "--column=Choice",
                   "--hide-column=1", "--print-column=1", *rows])
    if not answer.isdecimal():
        raise Cancel()
    return pairs[int(answer)][0]


def entry(text, default=""):
    return call(["--inputbox", text, default],
                ["--entry", "--text", text, "--entry-text", default]).strip()


def directory(label, initial=Path.home()):
    folder = call(["--getexistingdirectory", str(initial), "--title", label],
                  ["--file-selection", "--directory", "--filename", str(initial) + "/", "--title", label])
    if not folder:
        raise Cancel()
    return Path(folder).resolve(strict=True)


@contextlib.contextmanager
def busy():
    proc = None
    if shutil.which("zenity"):
        proc = sp.Popen(["zenity", "--progress", "--pulsate", "--auto-close", "--no-cancel",
                         "--title", TITLE, "--width=500", "--text", "Preparing…"], stdin=sp.PIPE, text=True)
    def show(text):
        print(text, flush=True)
        if proc and proc.poll() is None:
            try:
                proc.stdin.write("# " + text + "\n")
                proc.stdin.flush()
            except BrokenPipeError:
                pass
        elif shutil.which("kdialog"):
            sp.run(["kdialog", "--passivepopup", text, "8", "--title", TITLE])
    try:
        yield show
    finally:
        if proc:
            with contextlib.suppress(BrokenPipeError):
                proc.stdin.close()
            try:
                proc.wait(timeout=3)
            except sp.TimeoutExpired:
                proc.terminate()
                proc.wait()
