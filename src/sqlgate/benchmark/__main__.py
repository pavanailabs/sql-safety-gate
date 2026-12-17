"""Command-line boundary for offline evidence and the hosted timing jobs."""

import argparse
import json
from pathlib import Path

from sqlgate.benchmark.runner import run
from sqlgate.benchmark.scoring import MAJORS, MODES, score
from sqlgate.benchmark.verify import calibrate, confirm, draw, freeze
from sqlgate.inputs import _unique
from sqlgate.sandbox import SandboxError


def load(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m sqlgate.benchmark")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser("sample")
    sample.add_argument("manifest", type=Path)
    sample.add_argument("seed", type=int)
    measure = commands.add_parser("time")
    measure.add_argument("major", choices=MAJORS)
    measure.add_argument("output", type=Path)
    measure.add_argument("--manifest", type=Path)
    measure.add_argument("--controls-lock", type=Path)
    for name in ("freeze", "score", "confirm", "calibrate"):
        cmd = commands.add_parser(name)
        cmd.add_argument("manifest", type=Path)
        cmd.add_argument("timings", type=Path, nargs=2)
        if name == "confirm":
            cmd.add_argument("confirmation", type=Path, nargs=2)
            cmd.add_argument("--run-url", required=True)
        if name in ("score", "calibrate"):
            cmd.add_argument("lock", type=Path)
        if name == "score":
            cmd.add_argument("reports", type=Path)
            cmd.add_argument("major", choices=MAJORS)
            cmd.add_argument("mode", choices=MODES)
    args = parser.parse_args()
    try:
        manifest = load(args.manifest) if args.manifest else None
        if args.command == "time":
            lock = load(args.controls_lock) if args.controls_lock else None
            if args.controls_lock and not isinstance(lock, dict):
                raise ValueError("invalid controls lock")
            run(args.major, args.output, manifest, controls_lock=lock)
            return
        if args.command == "sample":
            result = draw([c["id"] for c in manifest["cases"]], manifest["disputed"], args.seed)
        else:
            runs = [record for path in args.timings for record in load(path)]
            if args.command == "calibrate":
                result = calibrate(manifest, load(args.lock), runs)
            elif args.command == "confirm":
                repeat = [record for path in args.confirmation for record in load(path)]
                result = confirm(manifest, runs, repeat, args.run_url)
            else:
                result = freeze(manifest, runs)
            if args.command == "score":
                if result != load(args.lock):
                    raise ValueError("benchmark lock mismatch")
                result = score(manifest["cases"], load(args.reports), args.major, args.mode)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, SandboxError) as error:
        parser.error(str(error))
    except (OSError, KeyError, IndexError, TypeError, AttributeError):
        parser.error("missing or malformed benchmark evidence")


if __name__ == "__main__":
    main()
