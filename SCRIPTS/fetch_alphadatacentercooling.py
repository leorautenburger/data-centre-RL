"""Download the AlphaDataCenterCooling simulator and real-plant log.

Source:  https://github.com/wfzheng/AlphaDataCenterCooling
Paper:   S. Wu et al., Applied Energy 380, 125100 (2025). doi:10.1016/j.apenergy.2024.125100
Licence: none stated in the repository. It is therefore downloaded, not copied into this
         project; ask the authors before redistributing it.

The download is pinned to one commit, so everyone gets exactly the version this project
assessed. With git installed, the script clones and checks out that commit (git verifies the
content against the commit hash). Without git, it downloads GitHub's zip of the same commit.

Usage (from the repository root):
    python scripts/fetch_alphadatacentercooling.py
    python scripts/fetch_alphadatacentercooling.py --dest external/AlphaDataCenterCooling

Result: external/AlphaDataCenterCooling/ (about 80 MB), including
    Resources/AlphaDataCenterCooling_FMU.fmu          the simulator
    testing/RealWorld_Actions_Observations.csv        the real-plant log (29 MB)
"""
import argparse
import io
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO = "https://github.com/wfzheng/AlphaDataCenterCooling"
COMMIT = "1f4a704cd8ff8c3f2679fd88b1d30bdec04275d2"  # 7 Jan 2025
KEY_FILES = ["Resources/AlphaDataCenterCooling_FMU.fmu",
             "testing/RealWorld_Actions_Observations.csv"]


def run(*cmd):
    subprocess.run(cmd, check=True)


def with_git(dest: Path):
    if not (dest / ".git").exists():
        run("git", "clone", "--quiet", REPO + ".git", str(dest))
    run("git", "-C", str(dest), "fetch", "--quiet", "--depth", "1", "origin", COMMIT)
    run("git", "-C", str(dest), "checkout", "--quiet", COMMIT)


def with_zip(dest: Path):
    url = f"{REPO}/archive/{COMMIT}.zip"
    print(f"git not found; downloading {url}")
    with urllib.request.urlopen(url) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        top = z.namelist()[0].split("/")[0]          # AlphaDataCenterCooling-<commit>/
        tmp = dest.parent / (dest.name + ".tmp")
        z.extractall(tmp)
    if dest.exists():
        shutil.rmtree(dest)
    (tmp / top).rename(dest)
    shutil.rmtree(tmp)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", default="external/AlphaDataCenterCooling",
                    help="where to put it (default: %(default)s)")
    a = ap.parse_args()
    dest = Path(a.dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if shutil.which("git"):
        with_git(dest)
    else:
        with_zip(dest)

    missing = [f for f in KEY_FILES if not (dest / f).exists()]
    if missing:
        sys.exit(f"Download finished but these files are missing: {missing}")
    print(f"AlphaDataCenterCooling at commit {COMMIT[:7]} in {dest}")


if __name__ == "__main__":
    main()
