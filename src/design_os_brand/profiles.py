"""Find press profiles that are already on this machine. None is shipped here, because most may not be passed on."""
import os
from functools import lru_cache
from pathlib import Path

from PIL import ImageCms

from design_os_brand.record import digest

FOLDERS = ["/Library/ColorSync/Profiles", "~/Library/ColorSync/Profiles",
           "/Library/Application Support/Adobe/Color/Profiles", "/usr/share/color/icc", "~/.local/share/icc",
           "C:/Windows/System32/spool/drivers/color"]


@lru_cache
def _scan(folders):
    found = {}
    for folder in folders:
        root = Path(folder).expanduser()
        for path in sorted(root.rglob("*.ic[cm]")) if root.is_dir() else []:
            try:
                profile = ImageCms.getOpenProfile(str(path)).profile
            except (OSError, ImageCms.PyCMSError):
                continue
            if profile.xcolor_space.strip() == "CMYK" and profile.device_class.strip() == "prtr":
                name = (profile.profile_description or path.stem).strip()
                found.setdefault(digest(path), {"name": name, "path": str(path), "space": "CMYK"})
    return [{"sha256": key, **row} for key, row in found.items()]


def find():
    """Every CMYK press profile found, plus those in the folders named by DESIGN_OS_BRAND_PROFILES."""
    extra = [p for p in os.environ.get("DESIGN_OS_BRAND_PROFILES", "").split(os.pathsep) if p]
    return _scan(tuple(extra + FOLDERS))


def by_hash(sha256):
    return next((row for row in find() if row["sha256"] == sha256), None)
