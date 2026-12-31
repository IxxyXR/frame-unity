"""Prepare private managed copies of the tested Unity IL postprocessor for ARM64."""
import json
import struct
import tempfile
from pathlib import Path

RUNNER = "Unity.ILPP.Runner"


def managed_copy(source):
    # Linux x64 ReadyToRun images include both native code and managed IL.
    # Hide the native image directory so CoreCLR compiles the IL on ARM64.
    buf = bytearray(source)

    def read(fmt, offset):
        return struct.unpack_from("<" + fmt, buf, offset)[0]

    def require(valid):
        if not valid:
            raise ValueError("Unexpected Unity IL postprocessor format")

    def offset(rva, size):
        for section in range(table, table + count * 40, 40):
            delta = rva - read("I", section + 12)
            if 0 <= delta and delta + size <= read("I", section + 16):
                pos = read("I", section + 20) + delta
                require(pos + size <= len(buf))
                return pos
        raise ValueError("Invalid IL postprocessor image section")

    require(len(buf) >= 64 and buf[:2] == b"MZ")
    pe = read("I", 60)
    require(buf[pe:pe+4] == b"PE\0\0" and pe + 264 <= len(buf))
    require(read("H", pe + 4) == 0xFD1D and read("H", pe + 24) == 0x20B)
    require(read("I", pe + 40) == 0)
    count = read("H", pe + 6)
    table = pe + 24 + read("H", pe + 20)
    require(table >= pe + 256 and table + count * 40 <= len(buf))
    cli = offset(read("I", pe + 24 + 112 + 14 * 8), 72)
    require(read("I", cli) == 72 and read("I", cli + 16) in (4, 12))
    native = offset(read("I", cli + 64), 4)
    require(buf[native:native+4] == b"RTR\0")
    struct.pack_into("<H", buf, pe + 4, 0xAA64)
    buf[cli+64:cli+72] = bytes(8)
    return buf


def prepare(sdk, arm):
    source = sdk.parent / "Tools/BuildPipeline/Compilation" / RUNNER
    runtime = arm / "shared/Microsoft.NETCore.App/8.0.21"
    target = arm / "ilpp-6000.6.0f1"
    if (target / (RUNNER + ".dll")).is_file():
        return
    if not (source / (RUNNER + ".dll")).is_file() or not runtime.is_dir():
        raise RuntimeError("Missing Unity IL postprocessor or ARM runtime")
    with tempfile.TemporaryDirectory(dir=arm) as temp:
        stage = Path(temp) / "ilpp"
        stage.mkdir()
        for dll in source.glob("*.dll"):
            if not (runtime / dll.name).exists():
                (stage / dll.name).write_bytes(managed_copy(dll.read_bytes()))
        config = {"runtimeOptions": {"tfm": "net8.0",
                  "framework": {"name": "Microsoft.NETCore.App", "version": "8.0.21"},
                  "configProperties": {"System.Runtime.Serialization.EnableUnsafeBinaryFormatterSerialization": True}}}
        (stage / (RUNNER + ".runtimeconfig.json")).write_text(json.dumps(config))
        stage.rename(target)
