"""Command-line entry point of the fault-script contract (docs/contracts.md).

    python -m app.faults.inject --fault network_delay --target cart --duration 120

Run it from the ``backend/`` folder. It prints one JSON object on stdout:
``{"ok": true, "fault": ..., "target": ..., "start": ..., "end": ...}``.
Exit codes: 0 success, 1 fault failed, 2 fault type not implemented yet.
"""

import argparse
import json
import sys
import time
from collections.abc import Callable, Sequence

from app.domain.constants import MAX_FAULT_DURATION_SECONDS, MIN_FAULT_DURATION_SECONDS
from app.domain.enums import FaultType
from app.faults.registry import FaultRegistry, default_registry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="inject", description="Inject one fault, then undo it.")
    parser.add_argument("--fault", required=True, choices=[f.value for f in FaultType])
    parser.add_argument("--target", required=True, help="Service name, for example 'cart'")
    parser.add_argument(
        "--duration",
        required=True,
        type=int,
        help=f"Seconds the fault stays active ({MIN_FAULT_DURATION_SECONDS}-"
        f"{MAX_FAULT_DURATION_SECONDS})",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    registry: FaultRegistry = default_registry,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Run the CLI. ``registry`` and ``sleep`` are injectable so tests stay fast."""
    args = build_parser().parse_args(argv)
    if not MIN_FAULT_DURATION_SECONDS <= args.duration <= MAX_FAULT_DURATION_SECONDS:
        print(json.dumps({"ok": False, "error": "duration out of range"}), file=sys.stderr)
        return 1

    injector = registry.get(FaultType(args.fault))
    if injector is None:
        message = f"fault '{args.fault}' is not implemented yet"
        print(json.dumps({"ok": False, "error": message}), file=sys.stderr)
        return 2

    try:
        window = injector.run(args.target, args.duration, sleep=sleep)
    except Exception as exc:  # report any failure as JSON so the runner can log it
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        return 1

    print(json.dumps({"ok": True, "fault": args.fault, "target": args.target, **window.to_dict()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
