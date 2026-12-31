"""Generate a new Unity project from the user's installed URP template."""
import argparse
import json
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
VERSION = "6000.6.0f1"
SCENE = "Assets/Scenes/Empty.unity"


def change(text, key, value):
    result, count = re.subn(r"(?m)^( +)" + re.escape(key) + r": .*$",
                            lambda m: m[1] + key + ": " + value, text)
    if count != 1:
        raise ValueError(f"Unexpected template field {key}")
    return result


def camera_only(text):
    # Keep the camera's full serialized URP data and the scene settings.
    parts = re.split(r"(?=^--- !u!1 &|^--- !u!1660057539 &)", text, flags=re.M)
    header, camera, light, volume, roots = parts
    if "m_Name: Main Camera" not in camera or "m_AllowXRRendering: 1" not in camera:
        raise ValueError("Expected the XR-enabled template camera")
    transform = re.search(r"^--- !u!4 &(\d+)$", camera, re.M)[1]
    for key, value in {
        "m_ClearFlags": "2", "m_BackGroundColor": "{r: 0.04, g: 0.09, b: 0.17, a: 1}",
        "m_LocalPosition": "{x: 0, y: 0, z: 0}", "near clip plane": "0.05",
        "m_RenderPostProcessing": "0", "m_HDR": "0"
    }.items():
        camera = change(camera, key, value)
    return header + camera + roots.split("  m_Roots:")[0] + "  m_Roots:\n  - {fileID: " + transform + "}\n"


def generate(archive, root):
    def write(name, text):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    with tarfile.open(archive) as tar:
        prefix = "package/ProjectData~/"
        def read(name):
            return tar.extractfile(prefix + name).read().decode("utf-8-sig")

        deps = json.loads(read("Packages/manifest.json"))["dependencies"]
        packages = {k: deps[k] for k in ("com.unity.inputsystem", "com.unity.render-pipelines.universal")}
        for module in ("xr", "audio", "physics"):
            packages["com.unity.modules." + module] = "1.0.0"
        write("Packages/manifest.json", json.dumps({"dependencies": packages}, indent=2) + "\n")
        write("ProjectSettings/ProjectVersion.txt", f"m_EditorVersion: {VERSION}\n")
        write(SCENE, camera_only(read("Assets/Scenes/SampleScene.unity")))
        write(SCENE + ".meta", read("Assets/Scenes/SampleScene.unity.meta"))
        mobile = read("Assets/Settings/Mobile_RPAsset.asset.meta").split("guid: ")[1].splitlines()[0]
        pc = read("Assets/Settings/PC_RPAsset.asset.meta").split("guid: ")[1].splitlines()[0]
        for item in tar:
            name = item.name[len(prefix):]
            if not item.isfile() or not item.name.startswith(prefix) or ".." in Path(name).parts or name.startswith("/"):
                continue
            if not name.startswith(("ProjectSettings/", "Assets/Settings/", "Assets/Scenes.meta", "Assets/Settings.meta")):
                continue
            if name.startswith(("Assets/Settings/SampleScene", "Assets/Settings/PC_")):
                continue
            text = read(name).replace("Assets/Scenes/SampleScene.unity", SCENE)
            if name.endswith("/ProjectSettings.asset"):
                text = change(text, "productGUID", uuid.uuid4().hex)
                text = change(text, "companyName", "IxxyXR")
                text = change(text, "productName", "Frame VR Starter")
                text = re.sub(r"com\.Unity-?Technologies\.com\.unity\.template\.urp-?blank", "org.ixxyxr.framevrstarter", text)
            elif name.endswith("/EditorBuildSettings.asset"):
                text = text.split("  m_configObjects:")[0] + "  m_configObjects: {}\n"
            elif name.endswith("/GraphicsSettings.asset"):
                text = change(text, "m_CustomRenderPipeline", "{fileID: 11400000, guid: " + mobile + ", type: 2}")
            elif name.endswith("/QualitySettings.asset"):
                text = text.replace(pc, mobile)
            elif name.endswith("/Mobile_RPAsset.asset"):
                for key, value in {"SupportsHDR":"0", "MSAA":"2", "RenderScale":"1",
                                   "MainLightShadowsSupported":"0", "AnyShadowsSupported":"0"}.items():
                    text = change(text, "m_" + key, value)
            write(name, text)
    shutil.copytree(HERE / "Assets", root / "Assets", dirs_exist_ok=True)
    shutil.copy2(HERE / "libopenxr_loader.so.1", root / "Assets/LinuxXR/Plugins/Linux/x86_64")
    write(".gitignore", "/Library/\n/Temp/\n/Logs/\n/obj/\n/UserSettings/\n")


def create(archive, target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Choose a new project directory. Already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        project = Path(tmp) / "project"
        generate(archive, project)
        project.rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    create(args.template, args.destination)
