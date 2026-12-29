"""Relocate the Homebrew libraries used by the two macOS UI executables.

Run at build time only. A private development bundle still needs system
frameworks, ffmpeg and ffprobe. Ad hoc signatures are local, not notarized.
"""
from pathlib import Path
import shutil
import subprocess
import sys


def libraries(binary):
    rows = subprocess.check_output(["otool", "-L", binary], text=True).splitlines()[1:]
    return [row.strip().split(" (compatibility version")[0] for row in rows]


def bundle(folder):
    lib = folder / "lib"
    lib.mkdir()
    copies = {}
    pending = [folder / "desktop", folder / "rb-player"]

    def include(path):
        original = path.resolve(strict=True)
        if path.name in copies:
            if copies[path.name] != original:
                raise ValueError(f"Multiple libraries named {path.name}")
            return
        copies[path.name] = original
        target = lib / path.name
        shutil.copyfile(original, target)
        target.chmod(0o755)
        pending.append(target)

    # SDL2-compat opens SDL3 at runtime beside its own library.
    if any("/sdl2-compat/" in name for name in libraries(folder / "rb-player")):
        include(Path("/opt/homebrew/opt/sdl3/lib/libSDL3.dylib"))
    for binary in pending:
        args = []
        prefix = "@loader_path/"
        if binary.parent == lib:
            args += ["-id", prefix + binary.name]
        else:
            prefix += "lib/"
        for name in libraries(binary):
            if name.startswith(("/usr/lib/", "/System/Library/")):
                continue
            if name.startswith(("@rpath/", "@loader_path/")) and binary.parent == lib:
                path = copies[binary.name].parent / Path(name).name
            elif name.startswith("/opt/homebrew/"):
                path = Path(name)
            else:
                raise ValueError(f"Check shared library {name} in {binary.name}")
            if path.resolve() == copies.get(binary.name):
                continue
            include(path)
            args += ["-change", name, prefix + path.name]
        if args:
            subprocess.run(["install_name_tool", *args, binary], check=True)
            subprocess.run(["codesign", "--force", "-s", "-", binary], check=True)
            subprocess.run(["codesign", "--verify", binary], check=True)
    (folder / "libraries.txt").write_text("".join(f"{name} {src}\n" for name, src in sorted(copies.items())))


if __name__ == "__main__":
    bundle(Path(sys.argv[1]).resolve())
