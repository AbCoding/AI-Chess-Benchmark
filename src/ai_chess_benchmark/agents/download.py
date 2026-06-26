from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


PATRICIA_LATEST_RELEASE_API = "https://api.github.com/repos/Adam-Kulju/Patricia/releases/latest"
DEFAULT_INSTALL_DIR = Path("engines") / "patricia"


def install_patricia(
    install_dir: Path = DEFAULT_INSTALL_DIR,
    *,
    build_from_source: bool | None = None,
) -> Path:
    install_dir.mkdir(parents=True, exist_ok=True)
    target = install_dir / "patricia"

    release = _fetch_json(PATRICIA_LATEST_RELEASE_API)
    if build_from_source is None:
        build_from_source = sys.platform == "darwin"

    if build_from_source:
        _build_patricia_from_source(release, target)
    else:
        _download_patricia_binary(release, target)

    target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    _write_manifest(install_dir, release, target)
    return target


def _download_patricia_binary(release: dict[str, Any], target: Path) -> None:
    asset_name = _preferred_binary_asset_name()
    assets = release.get("assets", [])
    for asset in assets:
        if asset.get("name") == asset_name:
            _download_file(asset["browser_download_url"], target)
            return
    raise RuntimeError(f"No Patricia release asset found for this platform: {asset_name}")


def _build_patricia_from_source(release: dict[str, Any], target: Path) -> None:
    zip_url = release["zipball_url"]
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        archive = temp_path / "patricia.zip"
        _download_file(zip_url, archive)
        with zipfile.ZipFile(archive) as zip_file:
            zip_file.extractall(temp_path)

        source_roots = [path for path in temp_path.iterdir() if path.is_dir()]
        if not source_roots:
            raise RuntimeError("Patricia source archive did not contain a source directory.")

        engine_dir = source_roots[0] / "engine"
        subprocess.run(["make", "-B"], cwd=engine_dir, check=True)
        built_binary = engine_dir / "patricia"
        if not built_binary.exists():
            raise RuntimeError("Patricia build completed but no engine binary was produced.")
        shutil.copy2(built_binary, target)


def _preferred_binary_asset_name() -> str:
    if sys.platform.startswith("win"):
        return "patricia_v3.exe"
    return "patricia_v3"


def _fetch_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def _download_file(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "ai-chess-benchmark"})
    with urllib.request.urlopen(request, timeout=120) as response:
        with target.open("wb") as output:
            shutil.copyfileobj(response, output)


def _write_manifest(install_dir: Path, release: dict[str, Any], target: Path) -> None:
    manifest = {
        "engine": "Patricia",
        "release": release.get("name"),
        "tag_name": release.get("tag_name"),
        "source": release.get("html_url"),
        "path": str(target),
        "elo_agents": [f"patricia_{elo}" for elo in range(500, 2001, 100)],
        "elo_range": {"min": 500, "max": 2000, "step": 100},
    }
    (install_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download benchmark chess agents.")
    parser.add_argument("engine", choices=["patricia"], help="Engine family to install.")
    parser.add_argument("--install-dir", type=Path, default=DEFAULT_INSTALL_DIR)
    parser.add_argument("--build-from-source", action="store_true")
    args = parser.parse_args()

    if args.engine == "patricia":
        path = install_patricia(args.install_dir, build_from_source=args.build_from_source or None)
        print(f"Installed Patricia to {path}")


if __name__ == "__main__":
    main()
