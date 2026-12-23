"""Read-only boundary check. Default checks the real index, --candidate checks reviewed paths."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RETIRED = {"reports/dependence_lot_probs.csv", "reports/sensitivity_run.log"}
EMPTY = {"data/raw/.gitkeep", "data/processed/.gitkeep", "configs/.gitkeep",
         "notebooks/.gitkeep", "reports/.gitkeep"}


def inventory():
    text = (ROOT/"reports/staging_inventory.md").read_text(encoding="utf-8")
    items = re.findall(r"^- (?:Untracked |Modified )?\x60([^\x60]+)\x60", text, re.M)
    if not items or len(items) != len(set(items)):
        raise ValueError("Missing or duplicate inventory")
    return set(items)


def digest(path):
    data = path.read_bytes()
    if path.suffix not in {".png", ".woff2"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def reviewed():
    lines = (ROOT/"docs/reviewed_assets.sha256").read_text(encoding="utf-8").splitlines()
    return {name: sha for sha, name in (line.split("  ", 1) for line in lines)}


def check_candidate():
    checks = reviewed()
    items = inventory()
    protected = {n for n in items if Path(n).suffix in {".csv", ".png", ".json"}
                 or n.startswith("frontend/public/")}
    if (set(checks) - {n for n in checks if n.endswith(".woff2")}) != protected:
        raise ValueError("Unreviewed file or missing reviewed asset")
    for name in items:
        p = ROOT/name
        if (name in RETIRED or not p.is_file() or p.is_symlink()
                or not p.resolve().is_relative_to(ROOT) or ".." in Path(name).parts
                or Path(name).is_absolute() or "\\" in name
                or set(Path(name).parts) & {"data","models",".venv","node_modules",".git","dist"}
                or p.name.startswith(".env") or p.suffix in {".log",".key",".pem",".joblib",".pkl",".zip"}):
            raise ValueError("Unsafe or missing candidate file: "+name)
        if name in protected and digest(p) != checks[name]:
            raise ValueError("Review changed asset before release: "+name)
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    items = check_candidate()
    print("Reviewed source inventory:", len(items))
    if args.candidate:
        return
    def git(*cmd):
        return subprocess.check_output(["git", *cmd], cwd=ROOT)
    index = set(git("ls-files", "-z").decode().rstrip("\0").split("\0"))
    extra = index - items - EMPTY
    missing = items - index
    dirty = set(git("diff-files","--name-only","-z").decode().split("\0")) & index
    for name in EMPTY & index:
        if git("show", ":"+name):
            extra.add(name)
    if extra or missing or dirty:
        print("Outside inventory:", sorted(extra))
        print("Missing from index:", len(missing), "unstaged tracked changes:", len(dirty))
        raise SystemExit("NO-GO: Git index differs from reviewed source inventory")
    print("Index matches reviewed inventory")


if __name__ == "__main__":
    main()
