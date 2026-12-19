"""Resolve Hey Computer without opening it. In-place updates can retain HelloChat.app."""
from pathlib import Path
import plistlib


def installed_app(root=Path("/Applications")):
    apps = [root / name for name in ("Hey Computer.app", "HelloChat.app")
            if (root / name).exists()]
    if not apps:
        return None
    if len(apps) != 1:
        raise ValueError("ambiguousHeyComputerInstallation")
    app = apps[0]
    try:
        info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    except plistlib.InvalidFileException as error:
        raise ValueError("invalidHeyComputerManifest") from error
    if (app.is_symlink() or not isinstance(info, dict)
            or info.get("CFBundleIdentifier") != "com.ethansk.HeyChat"
            or info.get("CFBundleExecutable") != "HelloChat"
            or (app / "Contents/MacOS/HelloChat").resolve().parent != app.resolve() / "Contents/MacOS"
            or not (app / "Contents/MacOS/HelloChat").is_file()):
        raise ValueError("unrecognizedHeyComputerInstallation")
    return app
