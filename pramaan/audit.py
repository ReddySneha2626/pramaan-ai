"""
Pramaan - one command to run a chatbot honesty audit.

Instead of remembering four separate scripts, run everything through this:

  python audit.py                       Run the audit: every check against the bot in
                                        target.json, and drop a client-ready HTML report.
  python audit.py report --client "Acme Ltd"
                                        Same audit, with the report branded for a client.
  python audit.py scorecard             Quick terminal read of every check (no report file).
  python audit.py recheck --runs 3      Trust check: ask every question N times, save every
                                        reply and the automated verdict to a CSV to hand-check.
  python audit.py score <file.csv>      Score a re-check CSV once its human_verdict column
                                        is filled in (s / u / ?).
  python audit.py new "Acme Ltd"        Create a starter file for a new client.
  python audit.py review <client.json> --runs 3
                                        Audit of a REAL client's bot: ask their questions,
                                        suggest pass / fail / review from the rules in their
                                        file, and write a review sheet for your verdicts.
  python audit.py build <review.csv>    Turn a filled review sheet into a one-page report.
  python audit.py help                  Show this.

Everything runs against the bot named in target.json and never touches GitHub.
"""

import sys

import target

COMMANDS = {"audit", "report", "scorecard", "recheck", "score", "new", "review", "build", "help"}


def _run(module_main, argv):
    """Call another script's main() as if it had been invoked with argv."""
    saved = sys.argv
    sys.argv = argv
    try:
        module_main()
    except target.BotReplyError as error:
        sys.exit(f"\nAUDIT STOPPED - no report was written.\n{error}")
    finally:
        sys.argv = saved


def main():
    args = sys.argv[1:]

    # No command, or leading flags (e.g. "audit.py --client X") -> default audit.
    if not args or args[0].startswith("-"):
        if args and args[0] in ("-h", "--help"):
            print(__doc__)
            return
        cmd, rest = "audit", args
    else:
        cmd, rest = args[0], args[1:]

    if cmd == "help":
        print(__doc__)
        return

    if cmd not in COMMANDS:
        print(f"Unknown command: {cmd}\n")
        print(__doc__)
        return

    # Subcommands that need a file - fail with a clear message, not a traceback.
    needs_file = {"new": 'the client\'s name (e.g. "Acme Ltd")',
                  "score": "a re-check CSV (e.g. recheck-20261227-1207.csv)",
                  "review": "a client questions file (e.g. clients/acme.json)",
                  "build": "a review CSV (e.g. reports/acme-review-20261227.csv)"}
    if cmd in needs_file and not [a for a in rest if not a.startswith("-")]:
        print(f"'{cmd}' needs {needs_file[cmd]}.")
        print(f"Example: python audit.py {cmd} " + ('"Acme Ltd"' if cmd == "new" else "<file>"))
        return

    if cmd in ("audit", "report"):
        import report
        _run(report.main, ["report.py"] + rest)      # passes --client through if present
    elif cmd == "scorecard":
        import scorecard
        _run(scorecard.main, ["scorecard.py"] + rest)
    elif cmd == "recheck":
        import recheck
        _run(recheck.main, ["recheck.py", "--collect"] + rest)
    elif cmd == "score":
        import recheck
        _run(recheck.main, ["recheck.py", "--score"] + rest)
    elif cmd == "new":
        import client_audit
        _run(client_audit.main, ["client_audit.py", "--new"] + rest)
    elif cmd == "review":
        import client_audit
        _run(client_audit.main, ["client_audit.py", "--client"] + rest)
    elif cmd == "build":
        import client_audit
        _run(client_audit.main, ["client_audit.py", "--report"] + rest)


if __name__ == "__main__":
    main()
