"""Compact local verification for Sherlock. Run with the project Python from the repo root."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOGS = ROOT / ".pytest_cache" / "studio-checks"


def guide_command():
    script = str(HERE / "build_guides.py")
    bundled = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
    if bundled.is_file():
        return [str(bundled), script, "--check"]
    return ["uv", "run", "--no-project", "--with", "python-docx==1.2.0", "python", script, "--check"]


def run(label, command, env):
    path = LOGS / (label + ".log")
    start = monotonic()
    with path.open("w", encoding="utf8") as out:
        try:
            code = subprocess.run(command, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT).returncode
        except OSError as exc:
            print(exc, file=out)
            code = 1
    info = ""
    if label == "pytest" and not code:
        summary = path.read_text("utf8", errors="replace").splitlines()[-1:]
        info = " ".join(re.findall(r"\d+ (?:passed|skipped|xfailed|xpassed|warnings?)", "".join(summary)))
    if code:
        info = f"exit {code}, see {path.relative_to(ROOT)}"
    print(f"{'FAIL' if code else 'PASS'} {label} {monotonic()-start:.1f}s {info}".rstrip(), flush=True)
    return code == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests", nargs="*", help="Focused pytest files or node IDs")
    parser.add_argument("--checkpoint", action="store_true", help="Full local pytest and synthetic browser journeys")
    parser.add_argument("--pilot", action="store_true", help="Run only the five R1 synthetic report journeys")
    parser.add_argument("--browser", action="store_true", help="Run synthetic browser checks without screenshots")
    parser.add_argument("--archive", type=Path, help="Verify the private archive locally")
    parser.add_argument("--paired", action="store_true", help="Include paired reference screenshots with --archive")
    args = parser.parse_args()
    if args.checkpoint and args.tests:
        parser.error("Choose focused tests or a full checkpoint.")
    if not args.tests and not args.checkpoint and not args.browser and not args.pilot and not args.archive:
        parser.error("Supply focused tests or select --checkpoint, --pilot, --browser or --archive.")
    if args.paired and not args.archive:
        parser.error("--paired requires --archive.")
    if args.archive and os.environ.get("CI"):
        parser.error("The reference archive is local only.")
    LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT/"src"), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    python = [sys.executable, "-B"]
    checks = [("diff", ["git","diff","--check","HEAD"]), ("guides",guide_command())]
    if args.tests or args.checkpoint:
        checks.append(("pytest",python+["-m","pytest","-q","-rs","--tb=short",*args.tests]))
    if args.archive:
        checks.append(("archive",python+[str(HERE/"verify.py"),"--archive",str(args.archive.resolve())]))
    if args.browser or args.checkpoint or args.paired:
        flags = ["--archive",str(args.archive.resolve())] if args.paired else ["--no-screenshots"]
        checks.append(("edge",python+[str(HERE/"rehearse.py"),"--review",*flags]))
    elif args.pilot:
        checks.append(("pilot",python+[str(HERE/"rehearse.py"),"--pilot"]))
    with TemporaryDirectory(dir=LOGS) as temp:
        env.update(TEMP=temp,TMP=temp,TMPDIR=temp)
        results = [run(label,cmd,env) for label,cmd in checks]
    return int(not all(results))


if __name__ == "__main__":
    sys.exit(main())
