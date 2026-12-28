"""Command line: `spine [--root DIR] check|render|renumber|diagram|version|explain|query|next-id|migrate|modules|journal|proof`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__, api, archive, check, decide, diagram, export, journal, migrate, modules, project, proof, ready, render, resolve, renumber, rules, version, worktree


# the commands that take IDs or other arguments after the command
WITH_IDS = {"renumber", "explain", "query", "next-id", "journal", "diagram", "proof", "decide", "worktree", "archive"}


# the commands each option belongs to (US-0063 AC-2); --from is that of worktree add
_LOADING = ("check", "render", "renumber", "diagram", "query", "next-id", "proof", "decide", "ready",
            "export", "worktree", "archive", "resolve")
OPTIONS = (
    ("--without-tests", "without_tests", _LOADING),
    ("--complete", "complete", ("render",)),
    ("--evidence", "evidence", ("decide",)),
    ("--verification", "verification", ("decide",)),
    ("--output", "output", ("export",)),
    ("--current", "current", ("export",)),
    ("--from", "start", ("worktree",)),
    ("--by", "by", ("decide", "archive")),
    ("--dry-run", "dry_run", ("migrate", "decide", "archive")),
    ("--at", "at", ("query", "export")),
    ("--now", "now", ("version",)),
    ("--accept", "accept", ("ready",)),
)


def _given(args):
    return [(option, getattr(args, name) not in (None, False, []), commands) for option, name, commands in OPTIONS]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="spine", description="Check and render documentation after spine.")
    parser.add_argument("--root", default=".", help="repository root containing .spine/PROFILE.md (default: .)")
    parser.add_argument("--version", action="version", version=f"spine {__version__}")
    parser.add_argument("command", choices=["check", "render", "renumber", "diagram", "version", "explain", "query", "next-id", "migrate", "modules", "journal", "proof", "decide", "ready", "resolve", "export", "worktree", "archive"])
    parser.add_argument("ids", nargs="*", metavar="ID", help="renumber: OLD NEW, e.g. REQ-0005 REQ-0007, or several pairs OLD NEW OLD NEW …; archive: the folder of the archive, with --by ADR-NNNN; explain: name or number of a rule; query: kind of artifact; next-id: prefix; journal: read TRIGGER READ BEFORE, or instruction TEXT, or nothing to list; proof: story; decide: ACTION ID, e.g. release US-0001, withdraw US-0001, accept ADR-0003, reject ADR-0003, validate US-0001, confirm US-0001 AC-2, retire US-0001 [--by US-0002, ADR-0003 or its epic E-NAME]; worktree: add BRANCH or remove BRANCH; diagram: source files "
                             "(default: every diagram source whose image is not current)")
    parser.add_argument("--without-tests", action="store_true",
                        help="check: skip what needs test results (errors 8, 9, 10); render: read no test results and "
                             "leave the columns gate and acceptance and the reached level as they are, "
                             "whatever results lie in the folder")
    parser.add_argument("--complete", action="store_true",
                        help="render: the test results come from a complete run: write the columns gate and "
                             "acceptance down too, to no test or too low; without it render leaves a cell at "
                             "proven that the results say nothing about, as after a partial run")
    parser.add_argument("--evidence", nargs="+", default=[], metavar="PATH",
                        help="decide validate: the paths that prove the acceptance")
    parser.add_argument("--verification", metavar="TEXT",
                        help="decide validate: how and by whom the story was accepted")
    parser.add_argument("--output", metavar="FILE",
                        help="export: write the document to this file instead of the standard output")
    parser.add_argument("--current", action="store_true",
                        help="export: leave out superseded, retired, rejected and closed artifacts")
    parser.add_argument("--from", dest="start", metavar="REF",
                        help="worktree add: start the new branch from this commit, branch or tag instead of "
                             "the main branch")
    parser.add_argument("--by", metavar="ID",
                        help="decide retire: the successor, written to superseded_by; archive: the accepted ADR that decides it")
    parser.add_argument("--dry-run", action="store_true",
                        help="migrate, decide, archive: list the changes without writing anything")
    parser.add_argument("--at", metavar="REF",
                        help="query, export: read the artifacts as committed on a commit, branch or tag instead "
                             "of the working tree")
    parser.add_argument("--accept", metavar="US-NNNN",
                        help="ready: say whether this story can be accepted before the full build, where the "
                             "profile sets full_build_before_merge: true")
    parser.add_argument("--now", action="store_true",
                        help="version: look for a newer version now instead of at most once a day")
    args = parser.parse_args(argv)
    with_tests = not args.without_tests
    for option, value, commands in _given(args):  # US-0063 AC-2: an option that does nothing is refused
        if value and args.command not in commands:
            where = " and ".join([", ".join(commands[:-1]), commands[-1]] if len(commands) > 1 else commands)
            print(f"spine: {option} belongs to {where}, not to {args.command}", file=sys.stderr)
            return 2
    if args.ids and args.command not in WITH_IDS:  # US-0063
        print(f"spine: {args.command} takes no IDs ({' '.join(args.ids)}); it always works on the whole "
              f"project", file=sys.stderr)
        return 2

    if args.command == "explain":
        if len(args.ids) != 1:
            print("spine: explain needs the name or number of a rule, e.g. explain status-behind-result",
                  file=sys.stderr)
            return 2
        rule = rules.find(args.ids[0])
        if rule is None:
            names = ", ".join(r.name for r in rules.all_rules().values())
            print(f"spine: no rule '{args.ids[0]}'; rules: {names}", file=sys.stderr)
            return 2
        print(f"{rule.name} (error {rule.number}): {rule.short}\n\n{rule.long}")
        return 0

    if args.command == "version":
        try:
            lines = version.report(Path(args.root), now=args.now)
        except version.VersionError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        print("\n".join(lines))
        return 0

    if args.command == "modules":
        # set up the skills and manifests of the spokes the profile names (ADR-0044); works
        # without a profile, right after the installation
        try:
            lines = modules.setup(Path(args.root))
        except modules.ModulesError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        print("\n".join(lines))
        return 0

    if args.command == "journal":
        # works without loading the project: a session notes where spine did not suffice (US-0057)
        if not args.ids:
            print("\n\n".join(journal.entries(Path(args.root))) or "the journal is empty")
            return 0
        try:
            path = journal.add(Path(args.root), args.ids[0], args.ids[1:])
        except journal.JournalError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        print(f"noted in {path.relative_to(Path(args.root)).as_posix()}")
        return 0

    if args.command == "migrate":
        # before loading: the project may still have its profile in the old place
        try:
            changes = migrate.run(Path(args.root), dry_run=args.dry_run)
        except (migrate.MigrateError, ValueError) as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        if not changes:
            print(f"nothing to migrate: the project has model {migrate.recorded(Path(args.root))}")
            return 0
        for text in changes:
            print(("would " if args.dry_run else "") + text)
        if not args.dry_run:
            print("run 'render' and 'check' next; review the changes with 'git status' "
                  "and commit them on their own")
        return 0

    if args.command == "resolve":  # US-0091: before loading, a file may still hold conflict markers
        try:
            pending = resolve.unmerged(Path(args.root))
            if not pending:
                print("nothing to resolve: no file has a merge conflict")
                return 0
            clean, remaining = resolve.files(Path(args.root))
        except resolve.ResolveError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        if remaining:
            for rel, line, why in remaining:
                where = f"{rel}:{line}" if line else rel
                print(f"conflict: {where}: {why}, resolve it by hand")
            print(f"{len(remaining)} conflict(s) left; nothing marked as resolved. Resolve them, then run "
                  "resolve again", file=sys.stderr)
            return 1
        written = render.run(project.load(Path(args.root), with_tests=with_tests))
        resolve.stage(Path(args.root), sorted(set(clean) | set(written)))
        for rel in clean:
            print(f"resolved: {rel}")
        for rel in written:
            print(f"written: {rel}")
        print("all conflicts resolved and rendered; run check, then commit the merge")
        return 0

    try:
        proj = project.load(Path(args.root), with_tests=with_tests)
    except project.ProjectError as exc:
        print(f"spine: {exc}", file=sys.stderr)
        return 2

    if args.command in ("query", "next-id"):
        if len(args.ids) != 1:
            print(f"spine: {args.command} needs one argument, e.g. "
                  f"{'query story' if args.command == 'query' else 'next-id SEC'}", file=sys.stderr)
            return 2
        try:
            print(api.query(proj, args.ids[0], at=args.at) if args.command == "query"
                  else api.next_id(proj, args.ids[0]))
        except api.ApiError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.command == "archive":  # hub US-0104, ADR-0055: set up the specification anew
        if len(args.ids) != 1:
            print("spine: archive needs the folder of the archive, e.g. archive archiv --by ADR-0012", file=sys.stderr)
            return 2
        try:
            written, elsewhere, message = archive.run(proj, args.ids[0], args.by, args.dry_run)
        except archive.ArchiveError as exc:
            print(f"spine: {exc}; nothing written", file=sys.stderr)
            return 2
        for path in written:
            print(f"{'would write' if args.dry_run else 'written'}: {path}")
        for path in elsewhere:
            print(f"still names an archived ID, adjust by hand (as alt:ID): {path}")
        print(f"commit message: {message}")
        if not args.dry_run:
            print("run 'render' and 'check' next")
        return 0

    if args.command == "renumber":
        if len(args.ids) < 2 or len(args.ids) % 2:
            print("spine: renumber needs OLD and NEW, e.g. renumber REQ-0005 REQ-0007, or several pairs "
                  "OLD NEW OLD NEW …", file=sys.stderr)
            return 2
        try:
            if len(args.ids) == 2:
                changed, elsewhere = renumber.run(proj, *args.ids)
            else:  # hub US-0104 AC-3: a list, renamed in one step
                changed, elsewhere = renumber.run_many(proj, list(zip(args.ids[::2], args.ids[1::2])))
        except renumber.RenumberError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        for path in changed:
            print(f"changed: {path}")
        for path in elsewhere:
            print(f"still contains {args.ids[0] if len(args.ids) == 2 else 'a renumbered ID'}, adjust by hand: {path}")
        print("run 'render' and 'check' next")
        return 0

    if args.command == "diagram":
        targets = [Path(p) if Path(p).is_absolute() else Path(args.root) / p for p in args.ids]
        if not targets:
            targets = [source for source, _ in diagram.stale(proj)]
            if not targets:
                print("all diagram images are current")
                return 0
        try:
            for source in targets:
                print(f"written: {proj.rel(diagram.render(source.resolve()))}")
        except diagram.DiagramError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.command == "decide":  # US-0086: a decision of the person, written as its scribe
        if len(args.ids) < 2:
            print("spine: decide needs an action and an ID, e.g. decide release US-0001", file=sys.stderr)
            return 2
        try:
            changed, message, notes = decide.run(proj, args.ids[0], args.ids[1], args.ids[2:],
                                                 args.evidence, args.verification, args.dry_run, args.by)
        except decide.DecideError as exc:
            print(f"spine: {exc}; nothing written", file=sys.stderr)
            return 2
        if args.dry_run:
            for path in changed:
                print(f"would write: {proj.rel(path)}")
            for note in notes:
                print(f"warning: {note}")
            print(f"commit message: {message}")
            return 0
        for path in changed:
            print(f"written: {proj.rel(path)}")
        after = project.load(Path(args.root), with_tests=with_tests)
        for path in render.run(after):
            print(f"written: {path}")
        for note in notes:
            print(f"warning: {note}")
        after = project.load(Path(args.root), with_tests=with_tests)
        findings = check.run(after, with_tests=with_tests)
        story = after.by_id("story").get(args.ids[1])
        if args.ids[0] == "validate" and story is not None and check.full_build_before_merge(after):
            lacking = [f for f in findings if check.for_lack_of_results(after, story, f)]
            findings = [f for f in findings if f not in lacking]
            if lacking:  # accepted before the full build (US-0108 AC-5)
                print("warning: the full build is still to run before the merge: test results of "
                      f"{len({f.path for f in lacking})} other artifact(s) are missing")
        for finding in findings:
            print(finding)
        print(f"commit message: {message}")
        if findings:
            print(f"{len(findings)} error(s); do not commit before check reports OK", file=sys.stderr)
            return 1
        return 0

    if args.command == "ready":  # US-0088
        try:
            found = ready.reasons(proj) if args.accept is None else ready.acceptance_reasons(proj, args.accept)
        except ready.ReadyError as exc:  # US-0108
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        if found:
            print("not ready")
            for line in found:
                print(f"- {line}")
            return 1
        print("ready" if args.accept is None else "ready for acceptance")
        return 0

    if args.command == "worktree":  # US-0096: every working tree under .worktree/
        if len(args.ids) != 2 or args.ids[0] not in ("add", "remove"):
            print("spine: worktree needs add or remove and a branch, e.g. worktree add feat/export",
                  file=sys.stderr)
            return 2
        action, branch = args.ids
        if args.start is not None and action != "add":
            print("spine: --from belongs to worktree add", file=sys.stderr)
            return 2
        from . import repo
        main = repo.main_branch(proj.root, proj.profile)
        try:
            if action == "add":
                path, folder, written = worktree.add(proj.root, branch, main, args.start)
                for rel in written:
                    print(f"written: {rel}")
                print(f"worktree: {path}")
                print(f"project: {folder}")
            else:
                path, hints = worktree.remove(proj.root, branch, main)
                print(f"removed: {path}")
                print(f"deleted branch: {branch}")
                for hint in hints:
                    print(f"hint: {hint}")
        except worktree.WorktreeError as exc:
            print(f"spine: {exc}; nothing changed", file=sys.stderr)
            return 2
        return 0

    if args.command == "export":  # US-0094: the documentation as one document
        try:
            text = export.document(proj, current=args.current, at=args.at)
        except export.ExportError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
            print(f"written: {args.output}")
        else:
            sys.stdout.write(text)
        return 0

    if args.command == "proof":  # US-0067
        if len(args.ids) != 1:
            print("spine: proof needs one story, e.g. proof US-0001", file=sys.stderr)
            return 2
        try:
            print("\n".join(proof.lines(proj, args.ids[0])))
        except proof.ProofError as exc:
            print(f"spine: {exc}", file=sys.stderr)
            return 2
        return 0

    stale = project.stale_results(proj) if with_tests and args.command in ("render", "check") else None
    if stale:  # a hint, never an error (US-0078)
        proj.warnings.insert(0, stale)
        proj.results_stale = True
    proj.complete = args.complete

    if args.command == "render":
        if stale:
            print(f"warning: {stale}")
            proj.tests_loaded = False  # stale results count as none: cells and level stay (US-0083)
        for path in render.run(proj):
            print(f"written: {path}")
        if proj.held:  # US-0084
            stories = len({story for story, _, _ in proj.held})
            print(f"warning: left {len(proj.held)} cell(s) in {stories} stories at proven, which the test results "
                  f"do not prove, as after a partial test run; after a complete run, 'render --complete' "
                  f"confirms them or writes them down")
        return 0

    findings = check.run(proj, with_tests=with_tests)
    for warning in proj.warnings:
        print(f"warning: {warning}")
    for finding in findings:
        print(finding)
    if findings:
        print(f"{len(findings)} error(s)", file=sys.stderr)
        return 1
    print("OK" if with_tests else "OK (without test results: errors 8, 9 and 10 not checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
