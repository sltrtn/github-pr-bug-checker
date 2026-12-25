# GitHub PR Bug Checker

A small, working AI agent for reviewing pull request diffs. It uses the OpenAI Responses API's function calling to choose when to list changed files and read annotated patches. It reports likely bugs with citations to **added** lines, while the application verifies those citations before showing the report.

It can review a local diff or a GitHub PR. The included GitHub Actions workflow runs on each opened, updated, or reopened PR and puts the report in the workflow step summary.

## What this version does

- Reads a unified diff without executing code from the PR.
- Gives the model two bounded, read-only tools: `list_changed_files` and `read_patch`.
- Limits diff size and tool calls, and validates finding line numbers against added lines.
- Produces a Markdown report with high-confidence findings and review limits.
- Runs as a CLI and in a GitHub Actions workflow.

The reviewer sees the diff only. It cannot verify repository-wide behavior, run tests, or catch every bug. A clean report is not proof that a PR is safe.

## Local setup

Requires Python 3.10+, an [OpenAI API key](https://platform.openai.com/api-keys), and, for `--pr`, the [GitHub CLI](https://cli.github.com/) authenticated for the repository.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
export OPENAI_API_KEY="your-key"
pr-bug-checker --diff-file examples/buggy.diff --output report.md
```

For a real PR:

```bash
gh auth login
pr-bug-checker --pr 123 --repo OWNER/REPO --output report.md
```

The default model is `gpt-6.3-astra`. Override it with `OPENAI_MODEL` or `--model` if your account has another compatible Responses API model. Calls to the API may incur usage charges.

## Run automatically on each PR

1. Push this project to a GitHub repository.
2. In the repository settings, add an Actions secret named `OPENAI_API_KEY`.
3. Enable GitHub Actions. The workflow at `.github/workflows/pr-bug-check.yml` runs on `pull_request_target` and writes results to the check's **Summary** tab.

The workflow checks out only the trusted default branch. It downloads the PR diff as data and never checks out or executes the PR's code. The workflow token has read-only repository permissions. It does not post comments or modify the PR.

## Tests

```bash
python -m unittest discover -s tests -v
```

These tests use a fake model client, so they do not need an API key. They check diff line mapping, tool-result handoff, citation validation, and the tool-call limit. An end-to-end model review requires an API key and is not part of the automated tests.

## How to grow this agent

The `PatchStore` is the read-only data layer. `ReviewAgent` handles model turns and tool calls. Add new tools in `agent.py` for repository file context, test results, and issue history. A next version could fetch surrounding source from the PR head, run language-specific tests in an isolated environment, publish deduplicated inline comments, and track false positives. Keep the review core and tool permissions bounded as the agent grows.

The function calling loop follows the [official OpenAI function calling guide](https://developers.openai.com/api/docs/guides/function-calling).
