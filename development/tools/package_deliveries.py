"""Build the test and engine-independent deliveries from tracked repository files."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parents[2]
PACKAGES = {"temi_description", "temi_interfaces", "temi_control"}
SHARED_DOCS = {"跨模擬器對接.md", "URDF交付說明.md", "程式與ROS介面.md"}
SHARED_FILES = {
    "LICENSE", ".gitattributes",
    "ros2_workspace/run_common.sh", "ros2_workspace/verify_common.sh",
    "ros2_workspace/requirements-common.txt",
    "ros2_workspace/scripts/verify_description.py",
    "ros2_workspace/scripts/verify_common.py",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def shared_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return (
        path in SHARED_FILES
        or (len(parts) > 3 and parts[:2] == ("ros2_workspace", "src") and parts[2] in PACKAGES)
        or parts[:2] == ("docs", "mechanical")
        or (len(parts) == 2 and parts[0] == "docs" and parts[1] in SHARED_DOCS)
    )


def archive(destination: Path, root: str, files: dict[str, bytes]) -> dict:
    assert "SHA256SUMS" not in files
    files = dict(files)
    for name in files:
        parts = PurePosixPath(name).parts
        assert not PurePosixPath(name).is_absolute() and ".." not in parts
        assert not any(p in {".deps", ".git", ".venv", ".preview_venv", "__pycache__"} for p in parts), name
    files["SHA256SUMS"] = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items())).encode()
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as output:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(f"{root}/{name}", (2026, 12, 22, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            output.writestr(info, data)
    with zipfile.ZipFile(destination) as check:
        assert check.testzip() is None
        for name, data in files.items():
            assert check.read(f"{root}/{name}") == data
    checksum = digest(destination.read_bytes())
    destination.with_name(destination.name + ".sha256").write_text(f"{checksum}  {destination.name}\n")
    return {"file": destination.name, "root": root, "files": len(files), "bytes": destination.stat().st_size, "sha256": checksum}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--wheels-from", required=True, type=Path,
                        help="Previously verified full delivery ZIP containing offline vendor/wheels")
    args = parser.parse_args()
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    files = {path: (ROOT / path).read_bytes() for path in paths if path}
    assert "development/packaging/shared/README.md" in files, "Stage newly added packaging files before building"
    shared = {name: data for name, data in files.items() if shared_path(name)}
    shared["README.md"] = files["development/packaging/shared/README.md"].replace(b"../../../docs/", b"docs/")
    for script in ("install.sh", "build.sh", "run.sh", "verify.sh"):
        shared[f"ros2_workspace/{script}"] = files[f"development/packaging/shared/{script}"]
    # Track the last isolated-package checks when available, and preserve results/ for new runs.
    for name in ("shared_delivery.json",):
        path = f"development/validation/{name}"
        if path in files:
            shared[f"docs/validation/{name}"] = files[path]
    shared["ros2_workspace/results/.gitkeep"] = b""
    assert not any("temi_mujoco" in PurePosixPath(name).parts for name in shared)
    assert not any(name.startswith("development/vendor/") for name in shared)

    wheel_count = 0
    with zipfile.ZipFile(args.wheels_from) as source:
        for name in source.namelist():
            parts = PurePosixPath(name).parts
            if len(parts) < 3:
                continue
            relative = "/".join(parts[1:])
            if relative.startswith("vendor/"):
                relative = "development/" + relative
            if (relative.startswith("development/vendor/wheels/") and name.endswith(".whl")) or relative == "development/vendor/requirements-resolved.txt":
                files[relative] = source.read(name)
                wheel_count += relative.endswith(".whl")
    assert wheel_count > 0, "Offline wheels missing"
    args.output.mkdir(parents=True, exist_ok=True)
    reports = [
        archive(args.output / "temi_openarm_test.zip", "temi-openarm-sim", files),
        archive(args.output / "temi_openarm_shared.zip", "temi-openarm-shared", shared),
    ]
    result = {"packages": reports, "test_offline_wheels": wheel_count, "shared_ros_packages": sorted(PACKAGES)}
    (args.output / "package_report.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
