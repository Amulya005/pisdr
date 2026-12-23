"""Publication boundaries for the public fixtures and optional built Pages tree."""
import os
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend/public"
DIST = ROOT / "frontend/dist"
NOTICES = "THIRD_PARTY_NOTICES.txt"
FILES = {"demo.json", "template.csv", NOTICES}
PRIVATE = re.compile(
    r"(?i)(?:[a-z]:[\\/]+users[\\/]|/home/|/users/|-----BEGIN [A-Z ]*PRIVATE KEY"
    r"|AKIA[0-9A-Z]{16}|gh[pousr]_[a-z0-9]{30,}|[\w.-]+@[\w.-]+\.[a-z]{2,}"
    r"|customer (?:email|id|password|fname|lname|street|zipcode)|model\.joblib|data/raw/)"
)


def test_public_assets():
    assert {p.name for p in PUBLIC.iterdir()} == FILES
    demo = json.loads((PUBLIC / "demo.json").read_text(encoding="utf-8"))
    assert set(demo) == {"sample", "presets", "policies", "intervals"}
    with (PUBLIC / "template.csv").open(encoding="utf-8") as f:
        assert list(csv.DictReader(f)) == [{k: str(v) for k, v in demo["sample"].items()}]
    assert len(demo["presets"]) == 8
    for example in demo["presets"]:
        assert set(example) == {"name", "settings", "guide", "result"}
        assert not re.search(r"replan|toggle|turn on|slider|switch", example["guide"], re.I)
    for file in PUBLIC.iterdir():
        assert not file.is_symlink()
        assert not PRIVATE.search(file.read_text(encoding="utf-8"))


def test_release_inventory():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert not re.search(r"\b\d+\s+(?:tests passing|Python, \d+ component|tests\b)", readme)
    assert "reports/final_independent_corrections.md" in readme
    for link in re.findall(r"\]\(([^)]+)\)", readme):
        if not link.startswith(("http://", "https://")):
            assert (ROOT / link).is_file(), link
    inventory = (ROOT / "reports/staging_inventory.md").read_text(encoding="utf-8")
    for item in re.findall(r"^- (?:Untracked |Modified )?\x60([^\x60]+)\x60", inventory, re.M):
        path = Path(item)
        assert not path.is_absolute() and ".." not in path.parts
        assert not set(path.parts) & {"node_modules", ".venv", "data", "models", ".git"}
        assert not path.name.startswith(".env")
        assert path.suffix not in {".pkl", ".joblib", ".pem", ".key", ".sqlite"}
        assert (ROOT / path).is_file(), item


def test_build_boundary():
    # Source-only CI can exercise the same allowlist without installing Node.
    def allowed(name):
        return name in FILES | {"index.html"} or bool(re.fullmatch(
            r"assets/(?:index-[\w-]+\.(?:css|js)|inter-[\w-]+\.woff2)", name))
    for invalid in ("models/model.joblib", ".env", "data/raw/orders.csv",
                    "assets/users.json", "assets/index.js.map", "credentials.txt"):
        assert not allowed(invalid)
    if os.getenv("REQUIRE_PAGES_DIST") == "1":
        assert DIST.is_dir(), "Static Pages output is required"
    if DIST.exists():
        assert not DIST.is_symlink()
        assert {entry.name for entry in DIST.iterdir()} == FILES | {"assets", "index.html"}
        assert (DIST / "assets").is_dir()
        index = (DIST / "index.html").read_text(encoding="utf-8")
        assets = re.findall(r'(?:src|href)="\./(assets/[^"]+)"', index)
        assert sorted(Path(n).suffix for n in assets) == [".css", ".js"]
        assert {p.name for p in (DIST / "assets").iterdir() if p.suffix != ".woff2"} == {
            Path(n).name for n in assets
        }
        assert all((DIST / n).is_file() for n in assets)
        assert all((DIST / "assets" / f.name).is_file() and not f.is_symlink()
                   for f in (DIST / "assets").iterdir())
        for file in DIST.rglob("*"):
            assert not file.is_symlink()
            if file.is_dir():
                continue
            name = file.relative_to(DIST).as_posix()
            assert allowed(name), name
            if file.suffix != ".woff2":
                assert not PRIVATE.search(file.read_text(encoding="utf-8")), name
        for name in FILES:
            assert (DIST / name).read_bytes() == (PUBLIC / name).read_bytes()
        assert 'src="./assets/' in (DIST / "index.html").read_text(encoding="utf-8")


def test_notices_match_locked_runtime():
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text(encoding="utf-8"))
    notices = (PUBLIC / NOTICES).read_text(encoding="utf-8")
    for package, info in lock["packages"].items():
        if package and (not info.get("dev") or package == "node_modules/vite"):
            name = package.removeprefix("node_modules/")
            assert f"{name} {info['version']} | {info['license']}" in notices
    for phrase in ("Meta Platforms", "Lucide Contributors", "Cole Bemis", "Feather",
                   "ISC License", "The Inter Project Authors", "SIL OPEN FONT LICENSE",
                   "VoidZero Inc.", "Permission is hereby granted"):
        assert phrase in notices


def test_pages_manual_main_only():
    workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8-sig")
    assert re.findall(r"^on:\n((?: +.*\n)+)", workflow, re.M) == ["  workflow_dispatch:\n"]
    gate = "if: ${{ github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main' }}"
    assert "  candidate:\n    " + gate in workflow
    assert "  deploy:\n    " + gate + "\n    needs: candidate\n" in workflow
    assert "        " + gate + "\n        uses: actions/upload-pages-artifact@v4" in workflow
    assert re.findall(r"^ +path: (.+)$", workflow, re.M) == ["frontend/dist"]
    assert workflow.count("actions/upload-pages-artifact@") == 1
    assert workflow.count("actions/deploy-pages@") == 1
    candidate, deploy = workflow.split("\n  deploy:\n")
    assert "pages: write" not in candidate and "id-token: write" not in candidate
    assert "pages: write" in deploy and "id-token: write" in deploy
    assert "name: github-pages" in deploy and "actions/deploy-pages@v4" in deploy
    assert 'REQUIRE_PAGES_DIST: "1"' in candidate
    for check in ("npm run static", "tests/test_publication.py", "python scripts/publication_guard.py",
                  "Pages at /pisdr/"):
        assert candidate.index(check) < candidate.index("actions/upload-pages-artifact@")


def test_reviewed_static_payload():
    import hashlib
    pins = (ROOT/"docs/reviewed_assets.sha256").read_text(encoding="utf-8").splitlines()
    known = {name: sha for sha, name in (line.split("  ", 1) for line in pins)}
    for name in FILES:
        data = (PUBLIC/name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == known["frontend/public/"+name]
    notice = (PUBLIC/NOTICES).read_text(encoding="utf-8")
    for term in ("10.17632/8gx2fvg2k6.5", "licenses/by/4.0/", "licenses/by-nc-sa/4.0/", "Olist"):
        assert term in notice
    if DIST.exists():
        fonts = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in (DIST/"assets").glob("*.woff2")}
        assert len(fonts)==7
        assert fonts=={k:v for k,v in known.items() if k.endswith(".woff2")}
