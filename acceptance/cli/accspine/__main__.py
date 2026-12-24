"""Command line: `acceptance [--root DIR] coverage|protocol|uat-protocol|uat-read|uat-rehash|uat-record`
(ADR-0021, ADR-0022, hub US-0045, US-0013)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import project, spine_version, coverage, protocol, record, uat


def main(argv: Optional[List[str]] = None) -> int:
    try:
        return _main(argv)
    except project.DocspineMissing as exc:
        print(f"acceptance: {exc}", file=sys.stderr)
        return 2


def _main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="acceptance", description="Check acceptance tests against the acceptance criteria.")
    parser.add_argument("--root", default=".", help="repository root of the product (default: .)")
    parser.add_argument("--version", action="version", version=f"acceptance, delivered with spine {spine_version()}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("coverage", help="acceptance criteria without test case, layer violations")
    sub.add_parser("integration", help="the file of the integration acceptance/README.md names, the project's "
                                       "own (acceptance/integrations/) before the delivered one (US-0015)")
    p = sub.add_parser("protocol", help="the run protocol from the JUnit XML of a run")
    p.add_argument("files", nargs="+", metavar="JUNIT", help="JUnit XML of the first attempt, then of the repetitions")
    u = sub.add_parser("uat-protocol", help="a protocol for a user acceptance test, from the template (ADR-0022)")
    u.add_argument("--story", action="append", default=[], metavar="US-NNNN", help="a story to accept (repeatable, in order)")
    u.add_argument("--retest", action="store_true", help="a retest: only the open points")
    u.add_argument("--all", action="store_true", help="also criteria accepted before and covered by green automated tests")
    u.add_argument("--plan", action="store_true", help="print the proposed plan (JSON) instead of writing the protocol")
    u.add_argument("--input", metavar="PLAN.json", help="the plan to write (as --plan prints it, ordered and worded)")
    u.add_argument("--template", metavar="DOCX", help="another template (default: the one delivered with acceptance)")
    for name in ("commit", "date", "tester", "environment", "title"):
        u.add_argument(f"--{name}")
    r = sub.add_parser("uat-read", help="read a filled protocol back; with --write transfer the verdicts")
    r.add_argument("path", metavar="PROTOCOL", help="the filled protocol (.docx)")
    r.add_argument("--write", action="store_true", help="transfer the verdicts to acceptance/runs/req-results.json")
    r.add_argument("--environment", help="the environment, where the protocol names none")
    h = sub.add_parser("uat-rehash", help="manual verdicts given for another text of a criterion; with --write "
                                          "renew their fingerprint (only for a corrected wording, after approval)")
    h.add_argument("story", metavar="US-NNNN", help="the story")
    h.add_argument("criteria", nargs="+", metavar="AC-n", help="its criteria whose wording was corrected")
    h.add_argument("--write", action="store_true", help="write today's fingerprint to those verdicts")
    c = sub.add_parser("uat-record", help="verdicts per criterion as JSON, without a protocol document: write a "
                                          "protocol in Markdown and transfer the verdicts (US-0013)")
    c.add_argument("--input", required=True, metavar="FILE", help="the verdicts (JSON), - for standard input")
    c.add_argument("--dry-run", action="store_true", help="say what would be written, write nothing")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    if args.command == "coverage":
        findings = coverage.run(root)
        for f in findings:
            print(f)
        errors = [f for f in findings if f.is_error]
        print(f"{len(errors)} finding(s)" if errors else "OK", file=sys.stderr if errors else sys.stdout)
        return 1 if errors else 0

    if args.command == "integration":
        from . import integration
        name = integration.named(root)
        if not name:
            print("acceptance/README.md names no integration (\"… integration <name>\")", file=sys.stderr)
            return 1
        path = integration.find(root, name)
        if path is None:
            print(f"no integration {name}; looked in: " + ", ".join(integration.places(root, name)), file=sys.stderr)
            return 1
        print(path.relative_to(root).as_posix() if path.is_relative_to(root) else path)
        return 0

    if args.command == "protocol":
        try:
            path, message = protocol.run(root, [Path(f) for f in args.files])
        except protocol.ProtocolError as exc:
            print(exc, file=sys.stderr)
            return 1
        print(f"written: {path.relative_to(root).as_posix()}")
        print(message)
        return 0

    if args.command == "uat-record":
        return _uat_record(root, args)

    try:
        if args.command == "uat-protocol":
            return _uat_protocol(root, args)
        if args.command == "uat-rehash":
            keys = [f"{args.story} {c}" for c in args.criteria]
            print(json.dumps(uat.rehash(root, keys, write=args.write), ensure_ascii=False, indent=2))
            return 0
        return _uat_read(root, args)
    except uat.UatError as exc:
        print(f"acceptance: {exc}", file=sys.stderr)
        return 1


def _uat_protocol(root: Path, args) -> int:
    if args.input:
        try:
            data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise uat.UatError(f"{args.input}: cannot be read ({exc})")
        if not isinstance(data, dict):
            raise uat.UatError(f"{args.input}: a plan is a JSON object")
        if args.retest:
            data["kind"] = "retest"
    else:
        data = uat.plan(root, args.story, retest=args.retest, everything=args.all, environment=args.environment)
    for name in ("commit", "date", "tester", "environment", "title"):
        if getattr(args, name):
            data[name] = getattr(args, name)
    if args.plan:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    template = Path(args.template) if args.template else None
    path = uat.write_protocol(root, data, template)
    rows = sum(len(s.get("rows", [])) for s in data.get("sections", []))
    print(f"written: {path.relative_to(root).as_posix()}")
    print(f"{rows} row(s); fill in the column of the result with ok, nicht ok, unsicher or nicht geprüft")
    return 0


def _uat_record(root: Path, args) -> int:
    """Exit 2 and nothing written when the input is refused (US-0013 AC-4, AC-5)."""
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, ValueError) as exc:
        print(f"acceptance: {args.input}: cannot be read ({exc}); nothing written", file=sys.stderr)
        return 2
    try:
        report = record.record(root, data, dry_run=args.dry_run)
    except uat.TextChanged as exc:
        print(json.dumps({"text_changed": exc.changed}, ensure_ascii=False, indent=2))
        print(f"acceptance: {exc}", file=sys.stderr)
        return 2
    except uat.UatError as exc:
        print(f"acceptance: {exc}; nothing written", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _uat_read(root: Path, args) -> int:
    path = Path(args.path)
    path = path if path.is_absolute() else Path.cwd() / path
    if not path.is_file() and (root / args.path).is_file():
        path = root / args.path
    try:
        read_back = uat.read(root, path)
    except uat.docx.DocxError as exc:
        raise uat.UatError(str(exc))
    if args.write:
        environment = args.environment or read_back["header"].get("environment", "")
        read_back["transfer"] = uat.transfer(root, read_back, environment)
    print(json.dumps(read_back, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
