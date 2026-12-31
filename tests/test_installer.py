import base64
import hashlib
import io
import os
import shutil
import struct
import subprocess as sp
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import engine as e
import ilpp
import steam
import ui


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Frame test ")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.data = self.base / ".local/share/frame-unity"
        self.app = self.data / "app"
        self.lib = self.base / ".local/share/Steam/steamapps/common"
        self.root = self.base / "original editor"
        self.root.mkdir()
        self.use(patch.multiple(e, HOME=self.base, DATA=self.data, APP=self.app,
                   STATE=self.data / "settings.json", COMMON=self.lib,
                   APPLICATIONS=self.base / ".local/share/applications"))
        self.use(patch.dict(os.environ, HOME=str(self.base), XDG_CACHE_HOME=str(self.base / ".cache")))
        self.use(patch.object(steam, "running", return_value=False))

    def use(self, p):
        self.addCleanup(p.stop)
        return p.start()

    def fake(self):
        for path, content in {
            self.root / "Editor/Unity": 'if [ "$1" = -version ]; then echo 6000.6.0f1; else printf "%s\\n" "$@" > called; fi',
            self.root / "hub/usr/lib/unityhub/unity": "echo 1.0.1",
            self.lib / "FEX-Emu/usr/bin/FEX": 'exec "$@"',
            self.lib / "SteamLinuxRuntime_sniper/var/tmp-1/usr/lib/x86_64-linux-gnu/libgtk-3.so.0": ":",
            self.lib / "SteamLinuxRuntime_sniper/var/tmp-1/usr/lib/x86_64-linux-gnu/gdk-pixbuf-2.0/gdk-pixbuf-query-loaders": "echo libpixbufloader-png"
        }.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("#!/bin/bash\n" + content + "\n")
            path.chmod(0o755)

    def test_arm_dispatch_preserves_arguments(self):
        arm = self.base / "native tools"
        for name in ("dotnet", "original/dotnet"):
            tool = arm / name
            tool.parent.mkdir(exist_ok=True, parents=True)
            tool.write_text('#!/bin/bash\nprintf "%s\\n" "$0" "$@"\n')
            tool.chmod(0o755)

        def dispatch(*args):
            return sp.check_output(["bash", str(e.SRC / "assets/dotnet.sh"), *args],
                                   env=dict(os.environ, FRAME_UNITY_ARM=str(arm)), text=True).splitlines()

        bp = "/Unity Tools/ScriptCompilationBuildProgram.exe"
        self.assertEqual(dispatch(bp, "my project"), [str(arm / "dotnet"), bp, "my project"])
        for name in ("csc.dll", "VBCSCompiler.dll"):
            self.assertEqual(dispatch("exec", "/sdk/Roslyn/bincore/" + name, "@file name.rsp"),
                             [str(arm / "dotnet"), "exec", str(arm / "sdk/8.0.318/Roslyn/bincore" / name),
                              "@file name.rsp"])
        self.assertEqual(dispatch("exec", "/other.dll"), [str(arm / "original/dotnet"), "exec", "/other.dll"])

    def test_arm_rejects_wrong_version_before_download(self):
        with patch.object(e, "fetch") as fetch, self.assertRaises(RuntimeError):
            e.prepare_arm({"root": str(self.root), "version": "6000.3.0f1"}, print)
        fetch.assert_not_called()

    def test_arm_is_opt_in(self):
        self.fake()
        folder = e.minimal(self.root / "FrameMinimal", e.DEFAULT)
        state = {}
        app.register(state, {"version": e.DEFAULT, "root": str(self.root)})
        with patch.dict(os.environ, FRAME_UNITY_ARM="ignored"), patch.object(e, "prepare_arm") as prep:
            app.launch(state, folder)
        prep.assert_not_called()

    def test_arm_toggle_survives_reload(self):
        self.fake()
        state = {}
        app.register(state, {"version": e.DEFAULT, "root": str(self.root)})
        for enabled in (True, False):
            with patch.object(ui, "select", side_effect=["arm", "close"]), \
                    patch.object(ui, "ask", return_value=True), patch.object(ui, "message"), \
                    patch.object(ui, "busy"), patch.object(e, "prepare_arm") as prepare:
                app.manage(e.load())
            self.assertEqual(prepare.call_count, int(enabled))
            saved = e.load()
            self.assertEqual(saved["active"]["arm_build"], enabled)
            self.assertEqual(saved["editors"][0]["arm_build"], enabled)

    def test_ilpp_managed_copy_preserves_original(self):
        image = bytearray(1024)
        image[:2] = b"MZ"
        struct.pack_into("<I", image, 60, 64)
        struct.pack_into("<4sHH", image, 64, b"PE\0\0", 0xFD1D, 1)
        struct.pack_into("<H", image, 84, 240)
        struct.pack_into("<H", image, 88, 0x20B)
        struct.pack_into("<I", image, 312, 4096)
        struct.pack_into("<III", image, 340, 4096, 512, 512)
        struct.pack_into("<I", image, 512, 72)
        struct.pack_into("<I", image, 528, 4)
        struct.pack_into("<II", image, 576, 4224, 16)
        image[640:644] = b"RTR\0"
        original = bytes(image)
        result = ilpp.managed_copy(image)
        self.assertEqual(image, original)
        self.assertEqual(result[576:584], bytes(8))
        self.assertEqual(struct.unpack_from("<H", result, 68)[0], 0xAA64)
        self.assertEqual(result[640:], original[640:])
        for offset in (0, 64, 68, 104, 512, 640):
            damaged = bytearray(original)
            damaged[offset] ^= 1
            with self.assertRaises(ValueError):
                ilpp.managed_copy(damaged)

    def test_ilpp_rejects_incomplete_input(self):
        with self.assertRaises(ValueError):
            ilpp.managed_copy(b"MZ")
        with self.assertRaises(RuntimeError):
            ilpp.prepare(self.root / "sdk", self.root)
        self.assertFalse((self.root / "ilpp-6000.6.0f1").exists())

    def test_arm_helpers_export_path_when_missing(self):
        host = self.base / "dotnet"
        host.write_text('#!/bin/bash\n/usr/bin/env | grep "^PATH="\nuname -s\n')
        host.chmod(0o755)
        for script in ("dotnet.sh", "ilpp.sh"):
            result = sp.check_output(["/bin/bash", str(e.SRC / "assets" / script),
                                      "/Tools/ScriptCompilationBuildProgram.exe"],
                                     env={"FRAME_UNITY_ARM": str(self.base)}, text=True)
            self.assertTrue(result.startswith("PATH=/usr/bin:/bin"))
            self.assertIn(os.uname().sysname, result)

    def test_reuse_launch_uninstall(self):
        self.fake()
        folder = e.minimal(self.root / "FrameMinimal", e.DEFAULT)
        self.assertEqual(e.probe(self.root), e.DEFAULT)
        state = {}
        app.register(state, {"version": e.DEFAULT, "root": str(self.root)})
        self.assertEqual(state["recent"], [str(folder.resolve())])
        self.assertTrue((self.app / "steam-launch").stat().st_mode & 0o111)
        app.launch(state, folder)
        args = (self.root / "called").read_text().splitlines()
        self.assertIn(str(folder.resolve()), args)
        self.assertIn("--burst-disable-compilation", args)
        self.assertIn("-force-vulkan", args)
        self.assertTrue((self.base / ".cache/frame-unity/loaders.cache").is_file())
        with patch.object(ui, "ask", return_value=True), patch.object(ui, "message"):
            app.uninstall(state)
        self.assertTrue(e.project(folder))
        self.assertTrue((self.root / "Editor/Unity").exists())
        self.assertFalse((self.app / "steam-launch").exists())

    def test_no_project_overwrite(self):
        project = e.minimal(self.root / "Example 1", e.DEFAULT)
        with self.assertRaises(FileExistsError):
            e.minimal(project, e.DEFAULT)

    def test_personal_decline_never_activates(self):
        with patch.object(ui, "select", side_effect=["activate", "done"]), patch.object(ui, "ask", return_value=False), patch.object(app, "cli") as cli:
            app.license_menu({})
            cli.assert_not_called()

    def test_personal_explicit(self):
        with patch.object(ui, "select", side_effect=["activate","done"]), patch.object(ui, "ask", return_value=True), patch.object(ui, "message"), patch.object(ui.shutil, "which", return_value=None), patch.object(app, "cli") as cli:
            app.license_menu({})
            cli.assert_any_call({}, "license", "activate", "--personal", "--accept-eula")

    def test_steam_roundtrip(self):
        old = steam.ROOT + b"\0" + b"0\0" + steam.string("AppName","My Existing Game") + steam.integer("appid",75) + b"\x00tags\0" + steam.string("0","favourites") + steam.END*3
        path = self.base / "shortcuts.vdf"
        path.write_bytes(old)
        launcher = self.app / "steam-launch"
        steam.change(path, launcher)
        changed = path.read_bytes()
        self.assertIn(old[len(steam.ROOT):-1], changed)
        self.assertEqual(next(self.base.glob("*.frame-backup-*")).read_bytes(), old)
        steam.change(path, launcher)
        self.assertEqual(path.read_bytes(), changed)
        steam.change(path, launcher, True)
        self.assertEqual(path.read_bytes(), old)

    def test_corrupt_and_live_steam(self):
        path = self.base / "shortcuts.vdf"
        path.write_bytes(steam.ROOT + b"\x01broken")
        with self.assertRaises(ValueError):
            steam.change(path, self.app)
        with patch.object(steam,"running",return_value=True), self.assertRaises(RuntimeError):
            steam.change(path,self.app)
        self.assertEqual(path.read_bytes(), steam.ROOT + b"\x01broken")

    def test_filter(self):
        item = dict(platform="LINUX", architecture="X86_64", url="https://download.unity3d.com/a.tar.xz",
                    integrity="md5-"+base64.b64encode(bytes(16)).decode(),
                    downloadSize={"value":10}, installedSize={"value":20})
        result = {"results":[{"version":e.DEFAULT, "downloads":[item]}]}
        self.assertEqual(e.release(e.DEFAULT,result)[2], "00"*16)
        item["url"] = "https://example.org/a.tar.xz"
        with self.assertRaises(ValueError):
            e.release(e.DEFAULT,result)
        with self.assertRaises(ValueError):
            e.release("../../",result)

    def test_checksum(self):
        path = self.root / "archive"
        path.write_bytes(b"broken")
        with patch.object(sp, "run"), self.assertRaises(RuntimeError):
            e.fetch("https://example.org/",path,"sha256","00"*32)
        self.assertFalse(path.exists())

    def test_stage(self):
        source = self.root / "test.tar.xz"
        with tarfile.open(source, "w:xz") as t:
            info = tarfile.TarInfo("Editor/Unity")
            info.size=3
            t.addfile(info,io.BytesIO(b"abc"))
        def download(url,path,*args):
            shutil.copyfile(source,path)
        with patch.object(e,"release",return_value=("url","sha256","",10,10)), patch.object(e,"fetch",download), patch.object(sp,"Popen") as pop, patch.object(sp,"run"):
            pop.return_value.__enter__.return_value.wait.return_value=0
            with self.assertRaises(RuntimeError):
                e.install(self.base,e.DEFAULT,lambda _:None,test=lambda _: "wrong")
            self.assertFalse(list(self.base.glob("Frame-Unity-*")))
            r=e.install(self.base,e.DEFAULT,lambda _:None,test=lambda _: e.DEFAULT)
            self.assertTrue(e.managed(r))
            self.assertFalse(e.managed(dict(r,owner="0"*32)))
            self.assertEqual((Path(r["root"])/"Editor/Unity").read_bytes(),b"abc")

    def test_version_switch_keeps_original(self):
        state={}
        for root in ("old","new"):
            app.register(state,dict(root=str(self.base/root),version=e.DEFAULT))
        self.assertEqual(len(e.load()["editors"]),2)
        self.assertTrue(e.load()["active"]["root"].endswith("/new"))

    def test_install_extracted_cli_and_launcher(self):
        self.fake()
        source = self.base / "payload.tar.xz"
        with tarfile.open(source, "w:xz") as t:
            t.add(self.root / "Editor", arcname="Editor")
        hub = self.base / "data.tar.xz"
        with tarfile.open(hub, "w:xz") as t:
            t.add(self.root / "hub/usr", arcname="./usr")
        deb = self.base / "sample.deb"
        data = hub.read_bytes()
        header = f'{"data.tar.xz/":16}{0:<12}{0:<6}{0:<6}{"100644":8}{len(data):<10}`\n'.encode()
        deb.write_bytes(b"!<arch>\n"+header+data+(b"\n" if len(data)%2 else b""))
        def download(url,path,*args):
            shutil.copyfile(source if url == "test" else deb,path)
        with patch.object(e,"release",return_value=("test","sha256","",10,10)), patch.object(e,"fetch",download):
            record=e.install(self.base,e.DEFAULT,lambda _:None)
        self.assertTrue(e.managed(record))
        state={}
        app.register(state,record)
        folder=e.minimal(self.base / "test project",e.DEFAULT)
        # Execute the copied application in a fresh process, with a clean user home.
        sp.run([os.sys.executable,str(self.app/"app.py"),"launch","--path",str(folder)],check=True,timeout=15)
        installed=Path(record["root"])
        self.assertIn(str(folder.resolve()),(installed/"called").read_text())
        self.assertEqual(e.load()["recent"],[str(folder.resolve())])
        self.assertIn("launch",(e.APPLICATIONS/"frame-unity-launch.desktop").read_text())
        self.assertTrue((installed/"hub/usr/lib/unityhub/unity").is_file())

    def test_desktop_bootstrap_path(self):
        import shlex
        from urllib.parse import quote
        desktop = e.SRC / "Install Unity Editor.desktop"
        cmd=shlex.split(next(s[5:] for s in desktop.read_text().splitlines() if s.startswith("Exec=")))
        self.assertEqual(cmd[-1],"%k")
        script = self.base / "app.py"
        script.write_text("import sys;print(sys.argv[1])")
        for loc in [str(self.base/desktop.name),"file://"+quote(str(self.base/desktop.name))]:
            result=sp.check_output([os.sys.executable,*cmd[1:-1],loc],text=True)
            self.assertEqual(result.strip(),"setup")

    def test_existing_gui_path_and_steam_link(self):
        self.fake()
        self.use(patch.object(app.platform,"machine",return_value="aarch64"))
        self.use(patch.object(app.sys,"platform","linux"))
        self.use(patch.object(e,"check_runtime",return_value=[]))
        self.use(patch.object(ui,"ask",return_value=True))
        self.use(patch.object(ui,"message"))
        self.use(patch.object(ui,"directory",return_value=self.root))
        self.use(patch.object(ui,"select",side_effect=["adopt","add","close"]))
        profile=self.lib.parents[1]/"userdata/123/config"
        profile.mkdir(parents=True)
        app.setup({})
        state=e.load()
        self.assertEqual(state["steam"],[str(profile)])
        self.assertIn(b"Unity Editor (Frame)", (profile/"shortcuts.vdf").read_bytes())
        self.assertTrue(app.uninstall(state))
        self.assertEqual((profile/"shortcuts.vdf").read_bytes(),steam.ROOT+steam.END)

    def test_gui_signin_no_file(self):
        self.fake()
        program=self.root / "hub/usr/lib/unityhub/unity"
        program.write_text("#!/bin/bash\necho 'https://services.api.unity.com/example'\nsleep 0.1\n")
        with patch.object(ui,"select",return_value="wait") as choice, patch.object(ui,"message"):
            app.signin({"root":str(self.root)})
            choice.assert_called_once()
        self.assertFalse((self.root/"login.log").exists())

    def test_live_shortcut_match_is_path_specific(self):
        import frame_control as fc
        exe = "/home/test/.local/share/frame-unity/app/steam-launch"
        row = dict(exe='"' + exe + '"', name="Unity Editor (Frame)")
        self.assertEqual(fc.match([row], row["name"], exe), row)
        self.assertIsNone(fc.match([], row["name"], exe))
        with self.assertRaises(RuntimeError):
            fc.match([row], row["name"], "/some/other/editor")
        with self.assertRaises(RuntimeError):
            fc.match([row, row], row["name"], exe)

    def test_frame_control_payload_and_entries(self):
        import frame_control as fc
        import zipfile
        with zipfile.ZipFile(io.BytesIO(fc.payload())) as bundle:
            self.assertEqual(set(bundle.namelist()), set(e.PACK))
            self.assertNotIn("settings.json", bundle.namelist())
        e.integrate()
        for name, action in (("steam-launch", "last"), ("steam-setup", "manage")):
            path = self.app / name
            self.assertTrue(os.access(path, os.X_OK))
            self.assertIn("unset LD_PRELOAD", path.read_text())
            self.assertTrue(path.read_text().strip().endswith(action))

    def test_steam_overlay_excluded_from_editor(self):
        self.fake()
        (self.root / "Editor/Unity").write_text(
            '#!/bin/bash\ntest -z "${VK_INSTANCE_LAYERS-}" && test -z "${LD_LIBRARY_PATH-}"\n')
        args, env = app.command({"root":str(self.root)})
        env.update(SteamAppId="123", VK_INSTANCE_LAYERS="steam", LD_LIBRARY_PATH="/steam")
        sp.run(args, env=env, check=True)
