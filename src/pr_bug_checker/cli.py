"""Command line interface for local diffs and GitHub pull requests."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from .agent import ReviewAgent, make_openai_client
from .patch import PatchStore


def load_diff(args: argparse.Namespace) -> str:
    if args.diff_file:
        return Path(args.diff_file).read_text(encoding="utf-8")
    command = ["gh", "pr", "diff", str(args.pr), "--repo", args.repo]
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=40)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Could not fetch PR diff with gh: {exc}") from exc
    return result.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review a PR diff for likely bugs")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--diff-file", help="Path to a unified .diff or .patch file")
    source.add_argument("--pr", type=int, help="GitHub pull request number")
    parser.add_argument("--repo", help="GitHub owner/repo, required with --pr")
    parser.add_argument("--output", help="Save the Markdown report to this file")
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-6.3-astra"))
    args = parser.parse_args(argv)
    if args.pr is not None and (args.pr <= 0 or not args.repo):
        parser.error("--pr requires a positive number and --repo OWNER/REPO")
    try:
        patch = PatchStore(load_diff(args))
        agent = ReviewAgent(make_openai_client(), patch, model=args.model)
        report = agent.review()
        if args.output:
            Path(args.output).write_text(report + "\n", encoding="utf-8")
        print(report)
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Review failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
