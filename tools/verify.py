#!/usr/bin/env python3
"""Verify every documentation example against the real FREAK V3 compiler.

For each examples/*.fk the harness runs `freak build` (LLVM backend, the
shipping default) in an isolated working directory, then executes the produced
binary and records its stdout. Results land in examples/verified.json, which the
site generator embeds so every published snippet carries a real verdict.

Usage:
    python tools/verify.py --freak <path-to-freak.exe> --provenance <metadata.json> [--jobs N]
    # Partial debug runs also require --only NAME --output <separate-report.json>.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

from evidence import (diagnostic_expectations, expectations, file_hash, input_hash,
                      program_path, program_record)

# Codenames of releases that ship V3.5 (0.13-0.15 Maverick, 0.16 Afterburner,
# 0.17 Takemikazuchi, where V4 is the default and V3.5 is `--v3.5`).
V3_CODENAMES = ('Maverick', 'Afterburner', 'Takemikazuchi')
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
REJECTED = ROOT / "diagnostics" / "v3"
OUT = EXAMPLES / "verified.json"

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def strip_ansi(text: str) -> str:
    return ANSI.sub("", text)


def decode(raw: bytes) -> str:
    """Decode child output without universal-newline translation.

    Text mode folds a lone carriage return into a newline, which destroys
    exactly the bytes a same-line-printing example is about. Only the
    platform CRLF pairing is normalised here; a standalone CR is content.
    """
    text = raw.decode("utf-8", errors="replace")
    return text.replace(chr(13) + chr(10), chr(10))


def scrub(text: str, work: Path) -> str:
    """Replace the throwaway build directory with a stable placeholder.

    An example that prints argv[0] would otherwise bake this machine's
    username and a random temp directory into published output, and produce
    a spurious diff on every run.
    """
    raw = str(work)
    for variant in (raw, raw.replace(chr(92), "/"), raw.replace("/", chr(92))):
        text = text.replace(variant, "/build")
    # The separator that followed the directory is still platform-native.
    return text.replace("/build" + chr(92), "/build/")


def run(cmd, cwd, timeout=180, stdin_text=None, keep_ansi=False):
    environment = os.environ.copy()
    if keep_ansi:
        # Documentation captures the colour-enabled tutorial output regardless
        # of a developer terminal or CI runner's presentation preferences.
        environment.pop("NO_COLOR", None)
        environment.pop("FORCE_COLOR", None)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        input=stdin_text.encode() if stdin_text is not None else None,
        capture_output=True,
        timeout=timeout,
        env=environment,
    )
    out = decode(proc.stdout or b"")
    err = decode(proc.stderr or b"")
    if keep_ansi:
        return proc.returncode, out, err
    return proc.returncode, strip_ansi(out), strip_ansi(err)


def diagnostics(text: str) -> list[str]:
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        low = line.lower()
        if low.startswith("error") or "error:" in low or low.startswith("type error"):
            lines.append(line)
    return lines[:6]


def stage(src: Path, work: Path) -> tuple[Path, list[str], Path]:
    """Copy a program into the work folder: (build folder, build arguments, binary path).

    A single file is built by name. A project folder is built from inside it,
    and its binary sits beside the entry file its hangar.toml names.
    """
    if src.is_dir():
        folder = work / src.name
        shutil.copytree(src, folder)
        entry = tomllib.loads((src / "hangar.toml").read_text(encoding="utf-8"))["project"]["entry"]
        return folder, [], folder / Path(entry).with_suffix("")
    shutil.copy2(src, work / src.name)
    return work, [src.name], work / src.stem


def built_binary(base: Path) -> Path | None:
    for candidate in (base.with_name(base.name + ".exe"), base):
        if candidate.is_file():
            return candidate
    return None


def verify_one(freak: Path, src: Path, run_args: list[str], expectation: dict) -> dict:
    started = time.time()
    result = {
        "name": src.stem,
        **program_record(src),
        "compiled": False,
        "ran": False,
        "stdout": "",
        "errors": [],
        "backend": "llvm",
        "passed": False,
    }

    with tempfile.TemporaryDirectory(prefix="fkdocs_") as tmp:
        work, build_args, binary_base = stage(src, Path(tmp))
        if expectation.get("compiler"):
            # Since 0.17.0 a plain `freak build` uses V4. A listing that shows
            # V3.5 behaviour says so and is built with the flag readers need.
            build_args = [*build_args, "--v3.5"]
            result["compiler_line"] = expectation["compiler"]

        try:
            code, out, err = run([str(freak), "build", *build_args], work)
        except (subprocess.TimeoutExpired, OSError) as exc:
            result["errors"] = [f"build failed: {type(exc).__name__}"]
            return result

        combined = out + "\n" + err
        if code != 0 or "BUILD FAILED" in combined:
            result["errors"] = diagnostics(combined) or ["build failed"]
            result["elapsed_ms"] = int((time.time() - started) * 1000)
            return result

        result["compiled"] = True

        binary = built_binary(binary_base)
        if binary is not None:
            try:
                wanted_exit = expectation.get("exit_code", 0)
                options = {"timeout": 60, "keep_ansi": True}
                if "stdin" in expectation:
                    # Reviewed input is part of the claim: an interactive
                    # program is only verified for the lines it was fed.
                    options["stdin_text"] = expectation["stdin"]
                    result["stdin"] = expectation["stdin"]
                if run_args:
                    result["args"] = list(run_args)
                rcode, rout, rerr = run([str(binary)] + run_args, work, **options)
                result["ran"] = rcode == wanted_exit
                result["exit_code"] = rcode
                if wanted_exit:
                    # Recorded so an importer can tell a reviewed non-zero
                    # exit from a crash without reading expectations.json.
                    result["expected_exit_code"] = wanted_exit
                result["stdout"] = scrub(rout, work).removesuffix("\n")
                if rcode != wanted_exit:
                    result["errors"].append(f"execution exited with status {rcode}")
                elif result["stdout"] not in expectation["stdout_any_of"]:
                    result["errors"].append("stdout differs from the reviewed expectation")
                if rerr.strip():
                    result["stderr"] = scrub(rerr, work).strip()
            except (subprocess.TimeoutExpired, OSError) as exc:
                result["errors"].append(f"execution failed: {type(exc).__name__}")
        else:
            result["errors"].append("compiler reported success but produced no executable")

        if expectation.get("strict_borrow") and not result["errors"]:
            # The claim "also builds under --strict-borrow" is checked, not
            # assumed: the same source must build a second time with the flag.
            try:
                scode, sout, serr = run([str(freak), "build", *build_args, "--strict-borrow"], work)
                if scode != 0 or "BUILD SUCCESSFUL" not in sout + "\n" + serr:
                    result["errors"].append("build under --strict-borrow failed")
                else:
                    result["strict_borrow"] = True
            except (subprocess.TimeoutExpired, OSError) as exc:
                result["errors"].append(f"strict-borrow build failed: {type(exc).__name__}")
        elif expectation.get("strict_borrow") is False and not result["errors"]:
            # "Builds in the default mode only" is a claim as well: the strict
            # build must refuse the program, or the text has gone stale.
            try:
                scode, sout, serr = run([str(freak), "build", *build_args, "--strict-borrow"], work)
                if scode == 0 or "BUILD SUCCESSFUL" in sout + "\n" + serr:
                    result["errors"].append("documented as default mode only, but builds under --strict-borrow")
                else:
                    result["strict_borrow"] = False
            except (subprocess.TimeoutExpired, OSError) as exc:
                result["errors"].append(f"strict-borrow build failed: {type(exc).__name__}")

    result["passed"] = result["compiled"] and result["ran"] and not result["errors"]
    result["elapsed_ms"] = int((time.time() - started) * 1000)
    return result


DIAGNOSTIC_START = re.compile(r"^(type error|error|borrowck)\b")
DIAGNOSTIC_END = re.compile(r"(syntax|type/borrow) error\(s\)|BUILD FAILED")


def diagnostic_text(output: str) -> str:
    """The compiler's own diagnostic lines, without the build banner around them."""
    kept: list[str] = []
    started = False
    for raw in output.splitlines():
        line = raw.rstrip()
        if not started:
            if DIAGNOSTIC_START.match(line.strip()):
                started = True
                kept.append(line.strip())
            continue
        if DIAGNOSTIC_END.search(line):
            break
        # Progress ticks such as "Borrow checking (12ms)" are not diagnostics.
        if re.search(r"\(\d+ms\)\s*$", line):
            continue
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    return "\n".join(kept)


def verify_rejected(freak: Path, src: Path, expectation: dict) -> dict:
    """A rejected program passes only when the compiler refuses it for the reviewed reason.

    A crash, a timeout, or a different diagnostic is a failure: accepting any
    non-zero exit would let a compiler bug stand in for a language rule.
    """
    flags = list(expectation.get("flags", []))
    result = {
        "name": src.stem,
        **program_record(src),
        "flags": flags,
        "rejected": False,
        "message": "",
        "errors": [],
        "passed": False,
    }
    with tempfile.TemporaryDirectory(prefix="fkdocs_") as tmp:
        work, build_args, binary_base = stage(src, Path(tmp))
        try:
            code, out, err = run([str(freak), "build", *build_args, "--v3.5", *flags], work)
        except (subprocess.TimeoutExpired, OSError) as exc:
            result["errors"] = [f"build failed: {type(exc).__name__}"]
            return result
        combined = out + "\n" + err
        produced = built_binary(binary_base) is not None
        if "BUILD SUCCESSFUL" in combined or produced:
            result["errors"] = ["the compiler accepted a program documented as rejected"]
            return result
        if code == 0 or "BUILD FAILED" not in combined:
            result["errors"] = ["the build did not end in an ordinary compiler rejection"]
            return result
        result["rejected"] = True
        result["message"] = scrub(diagnostic_text(combined), work)
        missing = [part for part in expectation["contains"] if part not in result["message"]]
        if not result["message"]:
            result["errors"] = ["no diagnostic text was captured"]
        elif missing:
            result["errors"] = ["diagnostic is missing reviewed text: " + " | ".join(missing)]
    result["passed"] = result["rejected"] and not result["errors"]
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freak", required=True, help="path to the V3 freak binary")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default=None)
    ap.add_argument("--output", type=Path, default=OUT)
    ap.add_argument("--provenance", type=Path, required=True,
                    help="compiler provenance from tools/fetch_compiler.py")
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error("--jobs must be positive")
    if args.only and args.output.resolve() == OUT.resolve():
        ap.error("--only requires a separate --output; partial evidence must not replace the full report")
    expected = expectations(ROOT)
    rejected_expected = diagnostic_expectations(ROOT)
    provenance = json.loads(args.provenance.read_text(encoding="utf-8"))
    provenance.pop("binary", None)  # Do not publish local filesystem paths.

    freak = Path(args.freak).resolve()
    if not freak.exists():
        print(f"compiler not found: {freak}", file=sys.stderr)
        return 2
    if file_hash(freak) != provenance.get("compiler_sha256"):
        print("compiler does not match provenance", file=sys.stderr)
        return 2
    initial_input_hash = input_hash(ROOT)

    sources = [program_path(EXAMPLES, name) for name in sorted(expected)]
    if args.only:
        sources = [s for s in sources if s.stem == args.only]
    if not sources:
        print("no examples found", file=sys.stderr)
        return 2

    code, ver_out, _ = run([str(freak), "--version"], ROOT)
    if code != 0 or not ver_out.strip():
        print("compiler version probe failed", file=sys.stderr)
        return 2
    compiler_version = ver_out.strip().splitlines()[0] if ver_out.strip() else "unknown"
    if not any(name in compiler_version for name in V3_CODENAMES) or provenance['release'].lstrip('v') not in compiler_version:
        print("release is not the matching V3 compiler; refusing to mix generations", file=sys.stderr)
        return 2

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {
            pool.submit(verify_one, freak, src,
                        expected[src.stem].get("args", []),
                        expected[src.stem]): src
            for src in sources
        }
        for fut in concurrent.futures.as_completed(futures):
            res = fut.result()
            results[res["name"]] = res
            mark = "PASS" if res["passed"] else "FAIL"
            extra = "" if res["passed"] else "  :: " + "; ".join(res["errors"])
            print(f"{mark}  {res['name']}{extra}", flush=True)

    ordered = {k: results[k] for k in sorted(results)}

    rejected = {}
    if not args.only:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(verify_rejected, freak, program_path(REJECTED, name), rejected_expected[name])
                       for name in sorted(rejected_expected)]
            for fut in concurrent.futures.as_completed(futures):
                res = fut.result()
                rejected[res["name"]] = res
                mark = "PASS" if res["passed"] else "FAIL"
                extra = "" if res["passed"] else "  :: " + "; ".join(res["errors"])
                print(f"{mark}  rejected/{res['name']}{extra}", flush=True)
    rejected = {k: rejected[k] for k in sorted(rejected)}
    rejected_failed = sum(1 for r in rejected.values() if not r["passed"])

    payload = {
        "schema_version": 1,
        "generation": "v3",
        "channel": "release",
        "provenance": provenance,
        "input_sha256": initial_input_hash,
        "compiler": compiler_version,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total": len(ordered),
        "compiled": sum(1 for r in ordered.values() if r["compiled"]),
        "passed": sum(1 for r in ordered.values() if r["passed"]),
        "examples": ordered,
        "diagnostics": rejected,
    }
    if input_hash(ROOT) != initial_input_hash:
        print("inputs changed during verification; refusing to save evidence", file=sys.stderr)
        return 2
    # Rechecking the same inputs should not open daily timestamp-only update PRs.
    # Keep previous evidence only after the fresh run has passed in full.
    if args.output.exists() and payload["passed"] == payload["total"] and not rejected_failed:
        previous = json.loads(args.output.read_text(encoding="utf-8"))
        from evidence import validate
        try:
            validate(previous, ROOT)
        except (ValueError, KeyError, TypeError):
            pass
        else:
            if previous.get("provenance") == provenance:
                print("Fresh verification passed; existing publication evidence is unchanged")
                return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    failed = payload["total"] - payload["passed"] + rejected_failed
    print(f"\n{payload['passed']}/{payload['total']} examples compiled, ran, and matched expected output "
          f"with {compiler_version}")
    if rejected:
        print(f"{len(rejected) - rejected_failed}/{len(rejected)} rejected programs produced their reviewed diagnostic")
    print(f"wrote {args.output}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
