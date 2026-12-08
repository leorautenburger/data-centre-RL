"""Download the cooling-related part of CINECA's M100 ExaData dataset.

Source:  Zenodo, 12 records, one per period (see RECORDS below)
Paper:   A. Borghesi et al., "M100 ExaData: a data collection campaign on the CINECA's
         Marconi100 Tier-0 supercomputer", Scientific Data 10, 288 (2023).
         doi:10.1038/s41597-023-02174-3
Licence: CC BY 4.0. Redistribution is allowed with attribution (see data/m100/README.md).
Docs:    metric lists per plugin in the companion repository, https://gitlab.com/ecs-lab/exadata

The dataset is a partitioned Parquet dataset (month -> plugin -> metric), shipped as one
tarball per month, each holding every plugin (up to ~15 GB a month). This script streams each
month's tarball, keeps only the plugins asked for, and checks the download against Zenodo's
MD5 checksum. By default nothing but the kept plugins is written to disk, so you need space
only for those, not for the tarballs.

Default plugins (cooling, power and weather):
    vertiv     air-conditioning units: fan speed, free-cooling valve, compressor, setpoints
    schneider  rear-door liquid-cooling loop: temperature setpoint, pump and valve commands
    logics     power meters: air-conditioning, liquid-cooling, chiller and IT power
    weather    outdoor conditions
Others (e.g. ipmi for per-node temperatures, which is large) can be added with --plugins.

Default months: 21-04 to 22-09, when the cooling plugins have data.

Usage (from the repository root):
    python scripts/fetch_m100.py --list                      # show files and sizes, download nothing
    python scripts/fetch_m100.py --months 22-06              # one month, to check the data first
    python scripts/fetch_m100.py                             # the whole cooling period
    python scripts/fetch_m100.py --plugins vertiv logics --months 21-04:21-12
    python scripts/fetch_m100.py --keep-tarballs             # also keep the tarballs (resumable)

Result: data/raw/m100/<month partition>/<plugin partition>/<metric partition>/*.parquet
A month is marked finished with data/raw/m100/_done/<month>.json and skipped on later runs.

Note: checked against a locally built test archive only. Zenodo was not reachable from where
this was written, so run --list and one small month first to confirm the record layout.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tarfile
import time
import urllib.request
from pathlib import Path, PurePosixPath

API = "https://zenodo.org/api/records/{}"
DOWNLOAD = "https://zenodo.org/records/{}/files/{}?download=1"

# Zenodo record id -> months it covers (YY-MM). From the dataset's Zenodo entries.
RECORDS = {
    7588815: ["20-03", "20-04", "20-05", "20-06", "20-07", "20-08", "20-09", "20-10", "20-11", "20-12"],
    7589131: ["21-01", "21-02", "21-03", "21-04", "21-05", "21-06"],
    7589320: ["21-07", "21-08", "21-09"],
    7589630: ["21-10", "21-11", "21-12"],
    7589942: ["22-01", "22-02"],
    7590061: ["22-03"],
    7590308: ["22-04"],
    7590547: ["22-05"],
    7590555: ["22-06"],
    7590565: ["22-07"],
    7590574: ["22-08"],
    7590583: ["22-09"],
}
DEFAULT_PLUGINS = ["vertiv", "schneider", "logics", "weather"]
DEFAULT_MONTHS = "21-04:22-09"


# ---------- choosing what to download ----------

def all_months():
    return [m for ms in RECORDS.values() for m in ms]


def parse_months(spec):
    """'22-06', '21-04:22-09' or a list of either -> sorted list of YY-MM."""
    known = all_months()
    out = []
    for part in spec:
        if ":" in part:
            a, b = part.split(":")
            if a not in known or b not in known:
                sys.exit(f"Unknown month in {part!r}; the data covers {known[0]} to {known[-1]}")
            out += known[known.index(a): known.index(b) + 1]
        elif part in known:
            out.append(part)
        else:
            sys.exit(f"Unknown month {part!r}; the data covers {known[0]} to {known[-1]}")
    return sorted(set(out), key=known.index)


def record_files(record_id):
    """List a record's files from the Zenodo API: name, size, md5, download URL."""
    with urllib.request.urlopen(API.format(record_id), timeout=60) as r:
        meta = json.load(r)
    files = meta.get("files", [])
    if isinstance(files, dict):            # some API versions nest the list
        files = files.get("entries", [])
    out = []
    for f in files:
        key = f["key"]
        checksum = f.get("checksum", "")
        md5 = checksum.split(":", 1)[1] if checksum.startswith("md5:") else None
        link = f.get("links", {}).get("self", "")
        url = link if link.endswith("/content") else DOWNLOAD.format(record_id, key)
        out.append({"record": record_id, "key": key, "size": f.get("size", 0), "md5": md5, "url": url})
    return out


def month_of(filename):
    """Find a YY-MM month in a file name (e.g. '22-06.tar', 'm100_22-06.tar.gz')."""
    m = re.search(r"(?<!\d)(\d{2})[-_](\d{2})(?!\d)", filename)
    return f"{m.group(1)}-{m.group(2)}" if m else None


def plan(months):
    """Map each wanted month to its file on Zenodo."""
    jobs, unmatched = [], []
    for rec, rec_months in RECORDS.items():
        wanted = [m for m in rec_months if m in months]
        if not wanted:
            continue
        files = record_files(rec)
        by_month = {month_of(f["key"]): f for f in files}
        for m in wanted:
            if m in by_month:
                jobs.append({**by_month[m], "month": m})
            else:
                unmatched.append((rec, m, [f["key"] for f in files]))
    return jobs, unmatched


# ---------- keeping only the wanted plugins ----------

def wants(member_name, plugins):
    """True if a path inside the tarball belongs to one of the wanted plugins.
    Accepts partition folders written as 'plugin=vertiv_pub', 'vertiv_pub' or 'vertiv'."""
    for part in PurePosixPath(member_name).parts:
        name = part.split("=", 1)[1] if part.startswith("plugin=") else part
        name = name[:-4] if name.endswith("_pub") else name
        if name in plugins:
            return True
    return False


def safe_member(member, root):
    """Refuse absolute paths, '..' and links, so an archive cannot write outside root."""
    p = PurePosixPath(member.name)
    if p.is_absolute() or ".." in p.parts:
        return False
    if member.issym() or member.islnk() or member.isdev():
        return False
    return (root / Path(*p.parts)).resolve().is_relative_to(root.resolve())


class HashingReader:
    """Wraps a stream, computing MD5 and printing progress as it is read."""

    def __init__(self, raw, total, label):
        self.raw, self.total, self.label = raw, total, label
        self.md5, self.done, self.t0, self.last = hashlib.md5(), 0, time.time(), 0.0

    def read(self, n=-1):
        chunk = self.raw.read(n)
        self.md5.update(chunk)
        self.done += len(chunk)
        now = time.time()
        if now - self.last > 5 or not chunk:
            self.last = now
            pct = 100 * self.done / self.total if self.total else 0
            rate = self.done / max(now - self.t0, 1e-6) / 1e6
            print(f"  {self.label}: {self.done / 1e9:6.2f} GB ({pct:5.1f}%) at {rate:5.1f} MB/s", flush=True)
        return chunk

    def drain(self):
        while self.read(1 << 20):
            pass


def extract_stream(fileobj, out, plugins):
    """Read a tarball once, front to back, writing only the wanted plugins' files."""
    kept = 0
    with tarfile.open(fileobj=fileobj, mode="r|*") as tar:
        for member in tar:
            if member.isfile() and wants(member.name, plugins) and safe_member(member, out):
                # filter="data" adds the standard library's own safety checks where available
                extra = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
                tar.extract(member, out, set_attrs=False, **extra)
                kept += 1
    return kept


def fetch_month(job, out, plugins, keep_tarballs):
    month, url = job["month"], job["url"]
    print(f"{month}: {job['key']} ({job['size'] / 1e9:.1f} GB) from record {job['record']}")
    staging = out / f"_staging_{month}"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    if keep_tarballs:
        tar_path = out / "_tarballs" / job["key"]
        tar_path.parent.mkdir(parents=True, exist_ok=True)
        if not (tar_path.exists() and tar_path.stat().st_size == job["size"]):
            with urllib.request.urlopen(url, timeout=120) as r, open(tar_path, "wb") as f:
                reader = HashingReader(r, job["size"], month)
                shutil.copyfileobj(reader, f, 1 << 20)
        digest = md5_file(tar_path)
        with open(tar_path, "rb") as f:
            kept = extract_stream(f, staging, plugins)
    else:
        with urllib.request.urlopen(url, timeout=120) as r:
            reader = HashingReader(r, job["size"], month)
            kept = extract_stream(reader, staging, plugins)
            reader.drain()                          # hash the archive's tail as well
            digest = reader.md5.hexdigest()

    if job["md5"] and digest != job["md5"]:
        shutil.rmtree(staging)
        raise RuntimeError(f"{month}: checksum mismatch (got {digest}, Zenodo lists {job['md5']}); "
                           "nothing kept for this month, run again to retry")

    for item in staging.iterdir():                  # move the verified files into place
        target = out / item.name
        if target.exists():
            merge(item, target)
        else:
            item.rename(target)
    shutil.rmtree(staging, ignore_errors=True)

    done = out / "_done"
    done.mkdir(exist_ok=True)
    (done / f"{month}.json").write_text(json.dumps(
        {**job, "md5_checked": digest, "plugins": sorted(plugins), "files_kept": kept}, indent=2))
    print(f"  {month}: kept {kept} files, checksum {'OK' if job['md5'] else 'not listed'}")


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def merge(src, dst):
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir() and target.exists():
            merge(item, target)
        else:
            item.replace(target)


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--months", nargs="+", default=[DEFAULT_MONTHS],
                    help="months as YY-MM or ranges YY-MM:YY-MM (default: %(default)s)")
    ap.add_argument("--plugins", nargs="+", default=DEFAULT_PLUGINS,
                    help="plugins to keep (default: %(default)s)")
    ap.add_argument("--out", default="data/raw/m100", help="output folder (default: %(default)s)")
    ap.add_argument("--list", action="store_true", help="show the files and sizes, download nothing")
    ap.add_argument("--keep-tarballs", action="store_true",
                    help="also save each month's full tarball (needs up to ~15 GB a month; lets a "
                         "failed run resume without downloading again)")
    ap.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    a = ap.parse_args()

    months = parse_months(a.months)
    plugins = {p.lower().removesuffix("_pub") for p in a.plugins}
    out = Path(a.out)

    jobs, unmatched = plan(months)
    for rec, m, keys in unmatched:
        print(f"WARNING: no file for {m} recognised in record {rec}. Its files: {keys}")
    finished = {p.stem for p in (out / "_done").glob("*.json")} if (out / "_done").exists() else set()
    todo = [j for j in jobs if j["month"] not in finished]

    total = sum(j["size"] for j in todo)
    print(f"Months: {', '.join(j['month'] for j in jobs)}")
    print(f"Plugins kept: {', '.join(sorted(plugins))}")
    if finished & set(months):
        print(f"Already done, skipped: {', '.join(sorted(finished & set(months)))}")
    print(f"To download: {len(todo)} file(s), {total / 1e9:.1f} GB "
          f"({'saved to disk' if a.keep_tarballs else 'streamed; only kept plugins written'})")
    if a.list:
        for j in jobs:
            print(f"  {j['month']}  {j['key']:<40} {j['size'] / 1e9:6.1f} GB  record {j['record']}")
        return
    if not todo:
        print("Nothing to do.")
        return
    if not a.yes and input("Continue? [y/N] ").strip().lower() != "y":
        return

    out.mkdir(parents=True, exist_ok=True)
    failed = []
    for job in todo:
        try:
            fetch_month(job, out, plugins, a.keep_tarballs)
        except Exception as e:                      # keep going; report at the end
            print(f"  FAILED {job['month']}: {e}")
            failed.append(job["month"])
    if failed:
        sys.exit(f"Failed months (run again to retry): {', '.join(failed)}")
    print(f"Done. Data in {out}")


if __name__ == "__main__":
    main()
