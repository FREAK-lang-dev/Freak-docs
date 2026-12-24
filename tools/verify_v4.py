#!/usr/bin/env python3
"""Verify the V4 notes against one pinned development snapshot of the compiler.

V4 ("Maverick", the 00-unit architecture) has no release of its own. Every V4
claim in the documentation is therefore pinned to a single Freak-lang commit,
recorded in v4-snapshot.txt. Two ways to check it:

* --freak: the V4 preview bundled in the pinned V3 release (`freak v4 build`).
  The release must have been built from the pinned commit. This is the normal
  lane: readers can rerun every V4 card with the compiler they installed.
* --checkout: a Freak-lang working tree at the pinned commit, built with its
  own `build_v4.py` (for pins between releases): `src/compiler/v4/tools/`
  since the V4 folder tidy, `src/compiler/v4/` before it.

Two kinds of program live in examples-v4/:

* programs V4 must build and run, with reviewed output and exit code;
* programs V4 must reject, with the reviewed text of its diagnostic.

Results land in examples-v4/verified.json, labelled generation v4, channel
development. This report never certifies V3, and V3 evidence never certifies it.

Usage:
    python tools/verify_v4.py --freak <release freak binary> --provenance .work/compiler.json [--jobs N]
    python tools/verify_v4.py --checkout <path-to-Freak-lang-at-the-pinned-commit> [--jobs N]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import file_hash, pinned_release, pinned_snapshot, v4_expectations, v4_input_hash

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples-v4"
OUT = EXAMPLES / "verified.json"
REPOSITORY = "FREAK-lang-dev/Freak-lang"
# Where a pinned commit keeps build_v4.py: tools/ since Freak-lang's V4 folder
# tidy, the root of src/compiler/v4 before it. Older pins stay verifiable.
BUILD_SCRIPTS = (Path("src/compiler/v4/tools/build_v4.py"), Path("src/compiler/v4/build_v4.py"))
# How each lane ends an ordinary rejection (as opposed to a crash).
REJECTION_MARKERS = ("V4 compilation failed", "V4 compiler did not produce one successful LLVM module",
                     "; no program was produced")


def git(checkout: Path, *arguments: str) -> str:
    return subprocess.check_output(["git", "-C", str(checkout), *arguments], encoding="utf-8").strip()


def diagnostic_lines(output: str, src: Path) -> str:
    """The diagnostics V4 itself reports.

    Since 0.16.2 `freak v4` prints them for people: `error: ...` with the source
    line, up to a closing summary. build_v4.py and older releases print one
    `severity|span|message|detail` record per line.
    """
    kept = []
    readable = False
    for raw in output.splitlines():
        if raw.startswith("FREAK V4 preview:"):
            readable = False
        elif raw.startswith(("error: ", "warning: ")):
            readable = True
        if readable:
            # The folder belongs to the machine that ran the check.
            kept.append(raw.rstrip().replace(str(src.resolve()), src.name))
            continue
        line = raw.strip()
        fields = line.split("|")
        coded = len(fields) >= 3 and fields[0].isdigit() and "@" in fields[1]
        if coded or line.startswith("v4-native-contract-error="):
            kept.append(line)
    return "\n".join(kept).strip()


def missing_fragments(reviewed: str, diagnostic: str) -> list[str]:
    """`rejected_with` holds `|`-separated fragments; both formats must show each one."""
    return [part for part in reviewed.split("|") if part not in diagnostic]


def build_command(lane: dict, src: Path, binary: Path) -> tuple[list[str], Path]:
    """The command that builds one example, and the folder to run it in."""
    if lane["kind"] == "release":
        return [lane["freak"], "v4", "build", str(src.resolve()), f"--output={binary.resolve()}"], binary.parent
    return ([sys.executable, str(lane["build_script"]), str(src.resolve()), "-o", str(binary),
             "--compiler-opt", str(lane["compiler_opt"])], lane["checkout"])


def verify_one(lane: dict, src: Path, expectation: dict) -> dict:
    started = time.time()
    result = {
        "name": src.stem,
        "file": src.name,
        "source": src.read_text(encoding="utf-8"),
        "built": False,
        "passed": False,
        "errors": [],
    }
    with tempfile.TemporaryDirectory(prefix="fkdocs_v4_") as tmp:
        work = Path(tmp)
        binary = work / src.stem
        command, cwd = build_command(lane, src, binary)
        try:
            build = subprocess.run(command, cwd=str(cwd), capture_output=True, timeout=900)
        except (subprocess.TimeoutExpired, OSError) as exc:
            result["errors"] = [f"build failed: {type(exc).__name__}"]
            return result
        output = (build.stdout + b"\n" + build.stderr).decode("utf-8", errors="replace")
        produced = binary.exists() or binary.with_suffix(".exe").exists()
        result["built"] = build.returncode == 0 and produced

        if "rejected_with" in expectation:
            result["diagnostic"] = diagnostic_lines(output, src)
            if result["built"]:
                result["errors"] = ["V4 accepted a program documented as rejected"]
            elif produced or build.returncode == 0:
                # A rejection leaves a failing status and no program behind.
                result["errors"] = ["the build reported failure but left an executable, or success without one"]
            elif not any(marker in output for marker in REJECTION_MARKERS):
                # A crash or a toolchain failure is not a language rule.
                result["errors"] = ["the build did not end in an ordinary V4 rejection"]
            elif missing_fragments(expectation["rejected_with"], result["diagnostic"]):
                result["errors"] = ["diagnostic is missing the reviewed text"]
        elif not result["built"]:
            result["diagnostic"] = diagnostic_lines(output, src)
            result["errors"] = ["V4 did not build a program documented as working"]
        else:
            target = binary if binary.exists() else binary.with_suffix(".exe")
            try:
                run = subprocess.run([str(target)], cwd=str(work), capture_output=True,
                                     timeout=60, stdin=subprocess.DEVNULL)
            except (subprocess.TimeoutExpired, OSError) as exc:
                result["errors"] = [f"execution failed: {type(exc).__name__}"]
            else:
                text = run.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
                result["exit_code"] = run.returncode
                result["stdout"] = text.removesuffix("\n")
                if run.returncode != expectation.get("exit_code", 0):
                    result["errors"].append(f"exit code {run.returncode} differs from the reviewed expectation")
                if result["stdout"] not in expectation["stdout_any_of"]:
                    result["errors"].append("stdout differs from the reviewed expectation")
    result["passed"] = not result["errors"]
    result["elapsed_ms"] = int((time.time() - started) * 1000)
    return result


def release_lane(freak: Path, provenance: Path, pin: str) -> tuple[dict, dict] | None:
    """The V4 preview bundled in the pinned V3 release, built from the pinned commit."""
    try:
        meta = json.loads(provenance.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print(f"unreadable release provenance: {provenance}", file=sys.stderr)
        return None
    if meta.get("release") != pinned_release(ROOT):
        print(f"provenance names {meta.get('release')}, but v3-release.txt pins {pinned_release(ROOT)}",
              file=sys.stderr)
        return None
    if file_hash(freak) != meta.get("compiler_sha256"):
        print(f"{freak} is not the compiler this provenance describes; refusing to attribute its results",
              file=sys.stderr)
        return None
    if meta.get("compiler_commit") != pin:
        print(f"release {meta.get('release')} was built from {meta.get('compiler_commit')}, "
              f"but v4-snapshot.txt pins {pin}; refusing to mix snapshots", file=sys.stderr)
        return None
    try:
        version = subprocess.run([str(freak), "v4", "--version"], capture_output=True, text=True, timeout=60)
    except (subprocess.TimeoutExpired, OSError) as exc:
        print(f"freak v4 --version failed: {type(exc).__name__}", file=sys.stderr)
        return None
    source_hash = ""
    for line in version.stdout.splitlines():
        if line.startswith("Source input SHA256:"):
            source_hash = line.split(":", 1)[1].split()[0]
    if version.returncode != 0 or not source_hash:
        print("this release has no working V4 preview (freak v4 --version)", file=sys.stderr)
        return None
    try:
        commit_date = subprocess.check_output(
            ["gh", "api", f"repos/{REPOSITORY}/commits/{pin}", "--jq", ".commit.committer.date"],
            encoding="utf-8").strip()
    except (subprocess.CalledProcessError, OSError):
        print("could not read the pinned commit's date from GitHub", file=sys.stderr)
        return None
    lane = {"kind": "release", "freak": str(freak.resolve())}
    snapshot = {"repository": REPOSITORY, "commit": pin, "commit_date": commit_date,
                "release": meta["release"], "v4_source_input_sha256": source_hash}
    return lane, snapshot


def checkout_lane(checkout: Path, pin: str, compiler_opt: int) -> tuple[dict, dict] | None:
    """A Freak-lang working tree at the pinned commit, built with its own build_v4.py."""
    checkout = checkout.resolve()
    try:
        head = git(checkout, "rev-parse", "HEAD")
        dirty = git(checkout, "status", "--porcelain", "--untracked-files=all", "--", "src", "freakc")
        commit_date = git(checkout, "show", "-s", "--format=%cI", "HEAD")
    except (subprocess.CalledProcessError, OSError):
        print(f"not a usable Freak-lang checkout: {checkout}", file=sys.stderr)
        return None
    if head != pin:
        print(f"checkout is at {head}, but v4-snapshot.txt pins {pin}; refusing to mix snapshots", file=sys.stderr)
        return None
    if dirty:
        print("checkout has modified or untracked compiler files; V4 evidence must come from the pinned commit",
              file=sys.stderr)
        return None
    build_script = next((path for path in BUILD_SCRIPTS if (checkout / path).is_file()), None)
    if build_script is None:
        print("the pinned commit has no build_v4.py at " + " or ".join(map(str, BUILD_SCRIPTS)), file=sys.stderr)
        return None
    lane = {"kind": "checkout", "checkout": checkout, "compiler_opt": compiler_opt, "build_script": build_script}
    return lane, {"repository": REPOSITORY, "commit": pin, "commit_date": commit_date}


def substance(report: dict) -> dict:
    """A report without its timestamp and timings, which change on every run."""
    kept = {k: v for k, v in report.items() if k != "generated_utc"}
    examples = kept.get("examples")
    if isinstance(examples, dict):
        kept["examples"] = {name: {k: v for k, v in row.items() if k != "elapsed_ms"}
                            if isinstance(row, dict) else row for name, row in examples.items()}
    return kept


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--freak", type=Path,
                        help="freak binary of the pinned V3 release; its bundled `freak v4` builds the examples")
    source.add_argument("--checkout", type=Path,
                        help="Freak-lang working tree checked out at the commit in v4-snapshot.txt")
    ap.add_argument("--provenance", type=Path, default=ROOT / ".work/compiler.json",
                    help="with --freak: the release provenance written by tools/refresh.py")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--compiler-opt", type=int, choices=[0, 1, 2, 3], default=2,
                    help="with --checkout: optimization level of the bootstrap compiler (does not change semantics)")
    ap.add_argument("--output", type=Path, default=OUT)
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error("--jobs must be positive")

    pin = pinned_snapshot(ROOT)
    chosen = (release_lane(args.freak, args.provenance, pin) if args.freak
              else checkout_lane(args.checkout, pin, args.compiler_opt))
    if chosen is None:
        return 2
    lane, snapshot = chosen
    commit_date = snapshot["commit_date"]

    expected = v4_expectations(ROOT)
    initial = v4_input_hash(ROOT)
    sources = sorted(EXAMPLES.glob("*.fk"))
    if not sources:
        print("no V4 examples found", file=sys.stderr)
        return 2

    # Build the bootstrap compiler once before fanning out, so parallel jobs
    # share its cache instead of racing to create it.
    first = verify_one(lane, sources[0], expected[sources[0].stem])
    results = {first["name"]: first}
    print(f"{'PASS' if first['passed'] else 'FAIL'}  {first['name']}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(verify_one, lane, src, expected[src.stem])
                   for src in sources[1:]]
        for fut in concurrent.futures.as_completed(futures):
            res = fut.result()
            results[res["name"]] = res
            extra = "" if res["passed"] else "  :: " + "; ".join(res["errors"])
            print(f"{'PASS' if res['passed'] else 'FAIL'}  {res['name']}{extra}", flush=True)

    ordered = {name: results[name] for name in sorted(results)}
    payload = {
        "schema_version": 1,
        "generation": "v4",
        "channel": "development",
        "snapshot": snapshot,
        "input_sha256": initial,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total": len(ordered),
        "passed": sum(1 for r in ordered.values() if r["passed"]),
        "examples": ordered,
    }
    if v4_input_hash(ROOT) != initial:
        print("inputs changed during verification; refusing to save evidence", file=sys.stderr)
        return 2
    failed = payload["total"] - payload["passed"]
    # Rechecking the same inputs should not open timestamp-only update PRs:
    # keep the previous report when a full passing run says the same thing.
    if not failed and args.output.exists():
        try:
            previous = json.loads(args.output.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = None
        if isinstance(previous, dict) and substance(previous) == substance(payload):
            print("Fresh V4 verification passed; existing evidence is unchanged")
            return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"\n{payload['passed']}/{payload['total']} V4 examples matched their reviewed expectation "
          f"at snapshot {pin[:10]} ({commit_date})")
    print(f"wrote {args.output}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
