"""Checks content/config consistency in the rendered template, not the rendering itself.

Generic by design: every check here operates on whatever got rendered, rather
than hardcoding this repo's specific doc set; see answer_matrix.py for the
repo-specific piece, which a child template should edit alongside its own copier.yml
changes.
"""

import importlib.util
import json
import re
import subprocess  # noqa: S404
import sys
import tomllib
from pathlib import Path

import pytest
import yaml
from conftest import (
    RELEASE_FILES,
    _azdo_mentions,
    _git,
    _git_commit_all,
    _git_init_repo,
    _run,
    rendered_params,
)


def _extract_nav_paths(nav: list) -> list[str]:
    """Recursively collect every doc path referenced in a zensical nav.

    Returns:
        Every path string found, however deeply nested under section titles.

    """
    paths = []
    for entry in nav:
        if isinstance(entry, str):
            paths.append(entry)
        elif isinstance(entry, dict):
            for value in entry.values():
                if isinstance(value, str):
                    paths.append(value)
                elif isinstance(value, list):
                    paths.extend(_extract_nav_paths(value))
    return paths


def _load_nav(root: Path) -> tuple[Path, list] | None:
    """Load zensical.toml's docs_dir and nav, if both are configured.

    Returns:
        A (docs_dir, nav) tuple, or None if there's no zensical.toml or no nav defined
        (an absent nav means every file under docs_dir is auto-included by default, so
        there's nothing for either completeness check below to verify).

    """
    zensical_toml = root / "zensical.toml"
    if not zensical_toml.is_file():
        return None
    project = tomllib.load(zensical_toml.open("rb")).get("project", {})
    nav = project.get("nav")
    if not nav:
        return None
    return root / project.get("docs_dir", "docs"), nav


def _check_nav_completeness(root: Path) -> list[str]:
    """Verify every path zensical.toml's nav references exists under docs_dir.

    Neither `zensical build` nor `lychee` catch this: a build with a nav entry pointing
    at a missing file produces no warning, and lychee only checks links *within*
    existing files, never the nav config itself.

    Returns:
        One error string per nav entry pointing at a missing file.

    """
    loaded = _load_nav(root)
    if loaded is None:
        return []
    docs_dir, nav = loaded
    return [
        f"nav entry {rel_path!r} does not exist at {docs_dir / rel_path}"
        for rel_path in _extract_nav_paths(nav)
        if not (docs_dir / rel_path).is_file()
    ]


def _check_docs_in_nav(root: Path) -> list[str]:
    """Verify every markdown file under docs_dir is reachable from zensical.toml's nav.

    The inverse of _check_nav_completeness: catches a doc page that got added but never
    wired into the nav, so it renders but nobody can navigate to it.

    Returns:
        One error string per markdown file missing from the nav.

    """
    loaded = _load_nav(root)
    if loaded is None:
        return []
    docs_dir, nav = loaded
    nav_paths = {Path(p) for p in _extract_nav_paths(nav)}
    return [
        f"{md_file.relative_to(docs_dir)} is not referenced anywhere in the nav"
        for md_file in docs_dir.rglob("*.md")
        if md_file.relative_to(docs_dir) not in nav_paths
    ]


@pytest.mark.parametrize("answers", rendered_params())
def test_nav_completeness(rendered, answers):
    """Verify zensical.toml's nav and the rendered docs/ tree agree both ways."""
    errors = _check_nav_completeness(rendered) + _check_docs_in_nav(rendered)
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n\n".join(errors)  # noqa: S101


def _entry_tool(entry: str) -> str | None:
    """Extract the mise tool from a `mise x <tool> -- <command>` prek hook entry.

    Returns:
        The tool, as mise.toml's [tools] names it, or None if the entry doesn't follow
        that pattern (e.g. a hook that isn't backed by a mise-managed CLI at all).

    """
    match = re.match(r"mise x (\S+) -- ", entry)
    return match[1] if match else None


def _check_hook_tools_available(prek_toml: Path, mise_toml: Path) -> list[str]:
    """Verify every local prek hook's tool is installed in mise.toml.

    prek.toml.jinja gates each hook on the same condition as its tool's entry in
    mise.toml.jinja (ruff-check and ruff-format on `is_template`, jactionlint on
    `covers_github`), so every hook present in a render must have its
    tool, without guessing whether the hook would match a file. This catches a tool
    missing from mise.toml for one answer combination, such as jactionlint for an Azure
    DevOps Template project. Each hook names its tool as mise.toml does, so `mise x`
    installs only that tool.

    Returns:
        One error string per hook whose tool isn't installed.

    """
    if not prek_toml.is_file() or not mise_toml.is_file():
        return []
    prek_config = tomllib.load(prek_toml.open("rb"))
    installed_tools = set(tomllib.load(mise_toml.open("rb")).get("tools", {}))

    errors = []
    checked = 0
    for repo in prek_config.get("repos", []):
        if repo.get("repo") != "local":
            continue
        for hook in repo.get("hooks", []):
            tool = _entry_tool(hook.get("entry", ""))
            if tool is None:
                continue
            checked += 1
            if tool not in installed_tools:
                errors.append(
                    f"hook {hook['id']!r} needs {tool!r}, which isn't in "
                    "mise.toml's [tools]"
                )
    # A render with no matching entries means _entry_tool's pattern drifted from the
    # hook entry format, which would otherwise make this check silently pass.
    if not checked:
        errors.append(
            "no local prek hook entry matched the `mise x <tool> -- <command>` pattern"
        )
    return errors


@pytest.mark.parametrize("answers", rendered_params())
def test_hook_tools_available(rendered, answers):
    """Verify every prek hook in the render has its tool installed."""
    errors = _check_hook_tools_available(
        rendered / ".config" / "prek.toml", rendered / "mise.toml"
    )
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n\n".join(errors)  # noqa: S101


def _check_prek_pins_renovate_can_update(prek_toml: Path) -> list[str]:
    """Verify prek.toml pins nothing Renovate would leave stale.

    Renovate has no prek.toml manager (renovatebot/renovate#42254), so it never updates
    a remote hook repo's `rev` or a hook's `additional_dependencies`. A `local` hook
    running a tool mise pins, or a `builtin` hook that ships with prek, stays current
    through mise.toml instead.

    Returns:
        One error string per remote repo or hook with additional_dependencies.

    """
    if not prek_toml.is_file():
        return []
    errors = []
    for repo in tomllib.load(prek_toml.open("rb")).get("repos", []):
        name = repo.get("repo")
        if name not in ("local", "builtin"):
            errors.append(
                f"repo {name!r} isn't local or builtin, so Renovate can't update "
                "its rev"
            )
        errors += [
            f"hook {hook.get('id')!r} has additional_dependencies, which Renovate "
            "can't update"
            for hook in repo.get("hooks", [])
            if hook.get("additional_dependencies")
        ]
    return errors


@pytest.mark.parametrize("answers", rendered_params())
def test_prek_pins_renovate_can_update(rendered, answers):
    """Verify every prek hook is local or builtin, so mise.toml pins its tool."""
    errors = _check_prek_pins_renovate_can_update(rendered / ".config" / "prek.toml")
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n\n".join(errors)  # noqa: S101


def _check_python_lint_clean(dest: Path) -> list[str]:
    """Run the render's own ruff hooks over its rendered Python files.

    A `.py.jinja` file escapes this repo's own ruff hooks, which skip `.jinja`, so
    only a project that renders it and runs ruff (a Template one) finds out that its
    rendered form fails them.

    Returns:
        One error string per failing ruff command, with its output.

    """
    ruff_toml = dest / ".config" / "ruff.toml"
    if not ruff_toml.is_file():
        return []
    # --no-cache keeps ruff from writing into the render, which other tests share.
    config = ["--config", str(ruff_toml), "--no-cache"]
    commands = (
        ["ruff", "check", *config, "--output-format", "concise"],
        ["ruff", "format", *config, "--check"],
    )
    errors = []
    for command in commands:
        result = _run([*command, "."], cwd=dest)
        if result.returncode:
            output = result.stdout + result.stderr
            errors.append(f"{' '.join(command[:2])} failed:\n{output}")
    return errors


@pytest.mark.parametrize(
    "answers",
    rendered_params(
        lambda entry: (
            entry["project_type"] == "Template"
            and not entry.get("template_offers_azdo", True)
        )
    ),
)
def test_github_only_template_omits_azdo(rendered, answers):
    """Verify a template whose projects are always on GitHub documents GitHub alone.

    With template_offers_azdo false, covers_azdo is false, so every page leaves out what
    only Azure DevOps projects would read. A mention left gated on is_template alone
    shows up here.
    """
    mentions = _azdo_mentions(rendered)
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not mentions, "\n".join(mentions)  # noqa: S101


@pytest.mark.parametrize("answers", rendered_params())
def test_python_lint_clean(rendered, answers):
    """Verify the render's Python files pass its own ruff check and ruff format."""
    errors = _check_python_lint_clean(rendered)
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n\n".join(errors)  # noqa: S101


def _task_command_text(task: dict | str) -> str:
    """Flatten one _tasks entry's command into a single searchable string.

    A `command:` value is either a plain string or a list of argv parts (Copier runs
    the latter with shell=False); either way, joining into one string is enough for
    substring checks, without needing to know which form a given task uses.

    Returns:
        The command flattened into one space-joined string.

    """
    command = task.get("command", "") if isinstance(task, dict) else task
    return " ".join(command) if isinstance(command, list) else str(command)


def _check_azdo_pipelines_registered(dest: Path) -> list[str]:
    """Verify every .azurepipelines/*.yml file has a matching az pipelines create task.

    copier.yml.jinja hardcodes one explicit `az pipelines create --yml-path
    .azurepipelines/<file>` _tasks entry per pipeline file; a dynamic loop isn't
    possible in Copier's static _tasks list, so nothing else stops a newly-added
    pipeline file from silently never getting registered.

    Returns:
        One error string per pipeline file missing a matching _tasks entry.

    """
    pipelines_dir = dest / ".azurepipelines"
    copier_yml = dest / "copier.yml"
    if not pipelines_dir.is_dir() or not copier_yml.is_file():
        return []
    pipeline_files = sorted(
        f.name
        for f in pipelines_dir.glob("*.yml")
        if not f.name.startswith("template-")
    )
    data = yaml.safe_load(copier_yml.read_text(encoding="utf-8"))
    task_text = "\n".join(_task_command_text(task) for task in data.get("_tasks", []))
    return [
        f".azurepipelines/{name} has no matching 'az pipelines create --yml-path "
        f".azurepipelines/{name}' entry in _tasks"
        for name in pipeline_files
        if f".azurepipelines/{name}" not in task_text
    ]


@pytest.mark.parametrize("answers", rendered_params())
def test_azdo_pipelines_registered(rendered, answers):
    """Verify every Azure Pipelines file in the render has a matching _tasks entry."""
    errors = _check_azdo_pipelines_registered(rendered)
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n\n".join(errors)  # noqa: S101


@pytest.mark.parametrize("answers", rendered_params())
def test_azdo_api_urls_use_project_id(rendered, answers):
    """Verify Azure Pipelines REST calls name the project by ID, not by name.

    Azure DevOps substitutes $(System.TeamProject) unescaped, so a project name with a
    space breaks the URL (curl rejects it outright). The project ID is a GUID, which
    REST routes accept in place of the name.
    """
    pipelines = rendered / ".azurepipelines"
    offenders = [
        str(path.relative_to(rendered))
        for path in sorted(pipelines.rglob("*.yml"))
        if "$(System.TeamProject)/_apis" in path.read_text(encoding="utf-8")
    ]
    assert not offenders, offenders  # noqa: S101


# Files whose pins come from the parent template, in a render or in template/ (where a
# path segment can carry a Jinja gate, which _strip_gates removes before matching).
_PARENT_PINNED_FILE = re.compile(
    r"(^|/)(mise[^/]*\.toml|copier\.yml|\.github/(workflows|actions)/.+\.ya?ml"
    r"|\.azurepipelines/.+\.ya?ml)(\.jinja)?$"
)
_RENOVATE_MARKER = re.compile(r"renovate: datasource=\S+ depName=(\S+)")
# A pipx tool's with or expose list, then each pinned package in it.
_PIP_EXTRAS = re.compile(r'(?:with|expose) = \[((?:[^\]"]|"[^"]*")*)\]')
_PIP_EXTRA = re.compile(r'"([A-Za-z0-9_.-]+)(?:\[[^\]]*\])?==')
# A git-sourced pipx tool, which its custom manager names by repo. The [:] keeps
# lychee from reading the pattern as a URL.
_GIT_TOOL = re.compile(
    r'\[tools\."pipx:git\+https[:]//github\.com/([^/\s]+/[^"]+?)\.git"\]'
)
_ACTION_USES = re.compile(r"^\s*-?\s*uses:\s*([^./\s][^@\s]*)@", re.MULTILINE)
_PIPELINE_TASK = re.compile(r"^\s*-?\s*task:\s*([A-Za-z0-9_.-]+)@", re.MULTILINE)
_MISE_TABLE = re.compile(r'^(?:tools|tasks\.[\w-]+\.tools)\."?([^"\]]+)"?$')
_MISE_KEY = re.compile(r'^\s*"?([A-Za-z0-9:_./+-]+)"?\s*=\s*"')


def _strip_gates(path: str) -> str:
    """Drop the Jinja gates from a template/ path, such as {% if is_template %}.

    Returns:
        The path as it renders when every gate is true.

    """
    return re.sub(r"\{%.*?%\}", "", path)


def _mise_tool_names(text: str) -> set[str]:
    """Collect the tool names mise's own Renovate manager reads from a mise config.

    Returns:
        Each tool's key, from `[tools]` and a task's `tools` table, and each table name
        such as `tools."pipx:copier"`.

    """
    names = set()
    section = ""
    for line in text.splitlines():
        header = re.match(r"^\[(.+)\]\s*$", line)
        if header:
            section = header[1]
            if table := _MISE_TABLE.match(section):
                names.add(table[1])
            continue
        if section == "tools" or re.fullmatch(r"tasks\.[\w-]+\.tools", section):
            if key := _MISE_KEY.match(line):
                names.add(key[1])
    # A git-sourced pipx tool is left to its custom manager, which names it by repo.
    return {name for name in names if not name.startswith("pipx:git+")}


def _pinned_dependencies(root: Path) -> set[str]:
    """Collect every dependency Renovate finds in a tree's parent-pinned files.

    Returns:
        Each dependency in every name a Renovate manager gives it.

    """
    names = set()
    for path in root.rglob("*"):
        relative = _strip_gates(path.relative_to(root).as_posix())
        if not path.is_file() or not _PARENT_PINNED_FILE.search(relative):
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in (
            _RENOVATE_MARKER,
            _GIT_TOOL,
            _ACTION_USES,
            _PIPELINE_TASK,
        ):
            names.update(pattern.findall(text))
        for extras in _PIP_EXTRAS.findall(text):
            names.update(_PIP_EXTRA.findall(extras))
        if re.search(r"(^|/)mise[^/]*\.toml(\.jinja)?$", relative):
            names.update(_mise_tool_names(text))
    # An action's subdirectory (owner/repo/path) shares its repo's package name.
    return {"/".join(name.split("/")[:2]) for name in names}


def _parent_dependencies_rule(renovate_json: Path) -> dict | None:
    """Find the renovate_parent_dependencies rule in a rendered renovate.json.

    Returns:
        The package rule, or None if the render has none.

    """
    config = json.loads(renovate_json.read_text(encoding="utf-8"))
    return next(
        (
            rule
            for rule in config.get("packageRules", [])
            if "renovate_parent_dependencies" in rule.get("description", "")
        ),
        None,
    )


@pytest.mark.parametrize("answers", rendered_params())
def test_renovate_parent_dependencies_listed(rendered, template_source, answers):
    """Verify the parent-dependencies rule lists every dependency the template pins.

    The rule names each dependency, so a tool added to the template without being added
    to the rule would start opening PRs in projects that answered no. For a Template
    project, template/'s own pins (found by the custom managers) count too. An answer of
    yes renders no rule at all.
    """
    rule = _parent_dependencies_rule(rendered / "renovate.json")
    if answers.get("renovate_parent_dependencies"):
        # S101: `assert` is the normal, expected way to fail a pytest test.
        assert rule is None, rule  # noqa: S101
        return
    assert rule is not None  # noqa: S101
    pinned = _pinned_dependencies(rendered)
    if answers["project_type"] == "Template":
        pinned |= _pinned_dependencies(template_source / "template")
    missing = sorted(pinned - set(rule["matchPackageNames"]), key=str.lower)
    assert not missing, f"add these to renovate.json.jinja's rule: {missing}"  # noqa: S101


@pytest.mark.parametrize(
    "answers", rendered_params(lambda entry: not entry.get("releases", True))
)
def test_no_release_tooling_without_releases(rendered, answers):
    """Verify a project that doesn't publish releases gets none of the release tooling.

    The release files are gated by name, but Knope, the lifecycle question, the
    release pipeline, and maintenance lines also appear inside shared files, each
    behind its own condition.
    With a single docs version to publish, mike and its version selector go too.
    renovate.json's parent-dependencies rule still names Knope's and mike's packages,
    which is harmless.
    """
    errors = [f"{path} exists" for path in RELEASE_FILES if (rendered / path).exists()]
    if (rendered / ".config" / "zensical-overrides" / "main.html").exists():
        errors.append(".config/zensical-overrides/main.html exists")
    recorded = yaml.safe_load(
        (rendered / ".config" / "copier-answers.yml").read_text(encoding="utf-8")
    )
    if "lifecycle" in recorded:
        errors.append("copier-answers.yml records a lifecycle answer")
    needles = {
        "mise.toml": (
            "knope",
            "set-lifecycle",
            "start-release-line",
            "Release (Auto)",
            "mike",
        ),
        "mise.ci.toml": ("knope",),
        "renovate.json": ("Dependency-Update",),
        "README.md": ("lifecycle",),
        "zensical.toml": ("mike",),
        ".config/lychee.toml": ("mike",),
        ".github/workflows/docs-auto-zensical.yml": ("mike", "gh-pages"),
        ".github/settings.yml": ("release/",),
        "docs/maintaining/branching.md": ("maintenance line", "release/"),
    }
    for name, words in needles.items():
        path = rendered / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8").lower()
        errors.extend(
            f"{name} mentions {word!r}" for word in words if word.lower() in text
        )
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101


def _on(workflow: dict) -> dict:
    """Return a GitHub workflow's triggers.

    YAML 1.1 reads a bare `on` key as the boolean True, as PyYAML does.

    Returns:
        The workflow's `on` mapping.

    """
    return workflow.get("on", workflow.get(True)) or {}


def _load_yaml(rendered: Path, name: str) -> dict | None:
    """Load a rendered YAML file, if it exists.

    Returns:
        Its contents, or None if the file wasn't rendered.

    """
    path = rendered / name
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None


def _release_line_ci_errors(rendered: Path) -> list[str]:
    """Check the release workflows or pipeline and branch protection cover release/*.

    Returns:
        A description of each gap.

    """
    errors = []
    prepare = _load_yaml(
        rendered, ".github/workflows/release-auto-preparereleasepr.yml"
    )
    if prepare and "release/*" not in _on(prepare).get("push", {}).get("branches", []):
        errors.append("Prepare Release PR doesn't run on pushes to release/*")
    publish = _load_yaml(rendered, ".github/workflows/release-auto-publishrelease.yml")
    if publish and "release/*" not in _on(publish).get("pull_request", {}).get(
        "branches", []
    ):
        errors.append("Publish Release doesn't run on PRs into release/*")
    if settings := _load_yaml(rendered, ".github/settings.yml"):
        includes = [
            ref
            for ruleset in settings.get("rulesets", [])
            for ref in ruleset.get("conditions", {})
            .get("ref_name", {})
            .get("include", [])
        ]
        if "refs/heads/release/*" not in includes:
            errors.append("no ruleset in .github/settings.yml covers release/*")
    pipeline = _load_yaml(rendered, ".azurepipelines/release-auto-release.yml")
    if pipeline and "release/*" not in pipeline.get("trigger", {}).get(
        "branches", {}
    ).get("include", []):
        errors.append("the release pipeline doesn't run on pushes to release/*")
    return errors


def _release_line_knope_errors(rendered: Path) -> list[str]:
    """Check knope.toml leaves the release branch and PR to the workflow or pipeline.

    Which branch and PR base apply depends on whether the run is on main or a line,
    and Knope's steps take neither as a variable.

    Returns:
        A description of each problem.

    """
    knope = tomllib.loads((rendered / "knope.toml").read_text(encoding="utf-8"))
    steps = next(
        (w["steps"] for w in knope["workflows"] if w["name"] == "autoupdate-knope-pr"),
        [],
    )
    commands = [step.get("command", "") for step in steps]
    if any(step["type"] == "CreatePullRequest" for step in steps) or any(
        "git push" in command or "git switch" in command for command in commands
    ):
        return [
            "knope.toml's autoupdate-knope-pr picks the release branch or opens the PR"
        ]
    return []


@pytest.mark.parametrize(
    "answers", rendered_params(lambda entry: entry.get("releases", True))
)
def test_release_lines_wired(rendered, answers):
    """Verify a project that publishes releases can release from maintenance lines.

    Template and Standard projects render the same release tooling, so every entry
    that publishes releases checks the same wiring: the release workflows or pipeline
    run on `release/*`, branch protection covers it, knope.toml leaves the branch and
    PR to them, `mise run start-release-line` starts a line, and the docs describe
    lines.
    """
    errors = _release_line_ci_errors(rendered) + _release_line_knope_errors(rendered)
    tasks = tomllib.loads((rendered / "mise.toml").read_text(encoding="utf-8"))["tasks"]
    if "start_release_line.py" not in tasks.get("start-release-line", {}).get(
        "run", ""
    ):
        errors.append("mise.toml has no start-release-line task running the script")
    pages = {
        "docs/maintaining/branching.md": "## Maintenance Lines",
        "docs/maintaining/releasing.md": "## Releasing from a Line",
    }
    for name, heading in pages.items():
        path = rendered / name
        if path.is_file() and heading not in path.read_text(encoding="utf-8"):
            errors.append(f"{name} has no {heading!r} section")
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101


def _stand_in_parent(path: Path) -> Path:
    """Build a stand-in parent template with releases in two majors and a prerelease.

    Returns:
        The parent's path, a git repo tagged v1.0.0 through v2.1.0.

    """
    _git_init_repo(path)
    for tag in ("v1.0.0", "v1.2.0", "v1.10.0", "v1.11.0-rc.0", "v2.0.0", "v2.1.0"):
        (path / "VERSION").write_text(tag, encoding="utf-8")
        _git_commit_all(path, tag)
        _git(["tag", tag], path)
    return path


def _copier_update_script(rendered: Path):
    """Load a render's scripts/copier_update.py as a module.

    Returns:
        The module.

    """
    spec = importlib.util.spec_from_file_location(
        "copier_update", rendered / "scripts" / "copier_update.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


@pytest.mark.parametrize(
    "answers", rendered_params(lambda entry: entry.get("project_type") == "Template")
)
def test_cli_retries_transient_errors(rendered, answers, monkeypatch):
    """Verify the integration-test scripts retry a gh or az call that fails transiently.

    Runs the rendered scripts/console.py's run() with subprocess stubbed out. A 5xx or
    499 from GitHub or Azure DevOps, or a dropped connection, is retried until the
    retries run out; any other failure, or a failure from another command, isn't.
    """
    spec = importlib.util.spec_from_file_location(
        "console_under_test", rendered / "scripts" / "console.py"
    )
    console = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(console)
    monkeypatch.setattr(console.time, "sleep", lambda _seconds: None)
    attempts = len(console._RETRY_DELAYS) + 1

    def calls(command: str, outputs: list[str]) -> tuple[int, int]:
        """Run `command` against stubbed outputs, the last of which succeeds.

        Returns:
            How many times it ran, and its final exit code.

        """
        made = []

        def fake_run(args, **_kwargs):
            made.append(args)
            failing = len(made) < len(outputs)
            return subprocess.CompletedProcess(
                args, int(failing), "", outputs[len(made) - 1]
            )

        monkeypatch.setattr(console.subprocess, "run", fake_run)
        result = console.run(command, "api", "user", capture=True, check=False)
        return len(made), result.returncode

    bad_gateway = "non-200 OK status code: 502 Bad Gateway"
    cases = {
        "gh 502, then success": (("gh", [bad_gateway, ""]), (2, 0)),
        "gh 499, then success": (("gh", ["HTTP 499: 499", ""]), (2, 0)),
        "az reset, then success": (("az", ["Connection reset by peer", ""]), (2, 0)),
        "gh 502 every time": (
            ("gh", [bad_gateway] * (attempts + 1)),
            (attempts, 1),
        ),
        "gh 404": (("gh", ["HTTP 404: Not Found", ""]), (1, 1)),
        "git 502": (("git", [bad_gateway, ""]), (1, 1)),
    }
    errors = [
        f"{name}: ran {result[0]}x, exit {result[1]}; expected {expected}"
        for name, (args, expected) in cases.items()
        if (result := calls(*args)) != expected
    ]
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101


@pytest.mark.parametrize(
    "answers", rendered_params(lambda entry: entry.get("project_type") == "Template")
)
def test_azdo_requeues_expired_pr_policy(rendered, answers, monkeypatch):
    """Verify the Azure DevOps integration test requeues an expired PR Validation.

    A merge to main while PR Validation runs expires its result, and Azure DevOps can
    leave the evaluation queued without starting a new build. Runs the rendered
    wait_for_pr_policy() against stubbed `az` output: an expired evaluation is queued
    again once per stale build, and a fresh queued one isn't.
    """
    script_path = rendered / "scripts" / "integration_test_azdo.py"
    if not script_path.is_file():
        pytest.skip("this template's projects are always on GitHub")
    monkeypatch.syspath_prepend(str(rendered / "scripts"))
    for name in ("console", "azure_cli", "docs_links", "repo_edits", "web_checks"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    spec = importlib.util.spec_from_file_location("azdo_under_test", script_path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setattr(script.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr(script, "save_pipeline_log", lambda *_args: None)

    def evaluation(status: str, build_id: int | None, *, expired: bool = False):
        context = {} if build_id is None else {"buildId": build_id}
        if expired:
            context["isExpired"] = True
        return {
            "evaluationId": "eval-1",
            "status": status,
            "context": context,
            "configuration": {"type": {"displayName": "Build"}},
        }

    def queues(states: list[dict]) -> tuple[str, int]:
        """Wait on a PR whose policy passes through `states`.

        Returns:
            The wait's result, and how many times it queued the evaluation.

        """
        remaining = list(states)
        queued = []

        def fake_az_poll(*args: str) -> str:
            if args[:4] == ("repos", "pr", "policy", "queue"):
                queued.append(args)
                return ""
            return json.dumps(
                [remaining.pop(0) if len(remaining) > 1 else remaining[0]]
            )

        monkeypatch.setattr(script, "az_poll", fake_az_poll)
        result = script.wait_for_pr_policy("https://dev.azure.com/org/", "proj", "7")
        return result, len(queued)

    expired_mid_run = [
        evaluation("running", 1),
        evaluation("queued", 1, expired=True),
        evaluation("queued", 1, expired=True),
        evaluation("running", 2),
        evaluation("approved", 2),
    ]
    waiting_for_an_agent = [evaluation("queued", None), evaluation("approved", 1)]
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert queues(expired_mid_run) == ("approved", 1)  # noqa: S101
    assert queues(waiting_for_an_agent) == ("approved", 0)  # noqa: S101


@pytest.mark.parametrize(
    "answers", rendered_params(lambda entry: entry.get("project_type") == "Template")
)
def test_key_vault_passes_data_answers(rendered, answers, monkeypatch):
    """Verify the Key Vault integration test adds each --data answer to its copy.

    A descendant template passes its own required answers this way. Runs the rendered
    copy_answers(): it keeps the Key Vault answer first, adds each --data value as a -d
    argument, and rejects one that isn't QUESTION=ANSWER.
    """
    scripts = rendered / "scripts"
    if not (scripts / "integration_test_azdo.py").is_file():
        pytest.skip("the Key Vault script imports the Azure DevOps one")
    monkeypatch.syspath_prepend(str(scripts))
    for name in (
        "console", "azure_cli", "docs_links", "repo_edits", "web_checks",
        "integration_test_azdo", "integration_test_github",
    ):  # fmt: skip
        monkeypatch.delitem(sys.modules, name, raising=False)
    spec = importlib.util.spec_from_file_location(
        "key_vault_under_test", scripts / "integration_test_key_vault.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    key_vault = ("-d", "secrets_store=Azure Key Vault")
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert script.copy_answers([]) == key_vault  # noqa: S101
    assert script.copy_answers(["acr_name=kvtest", "note=a=b"]) == (  # noqa: S101
        *key_vault, "-d", "acr_name=kvtest", "-d", "note=a=b",
    )  # fmt: skip
    with pytest.raises(SystemExit, match="QUESTION=ANSWER"):
        script.copy_answers(["acr_name"])


@pytest.mark.parametrize("answers", rendered_params())
def test_copier_update_stays_within_major(rendered, answers, tmp_path):
    """Verify `mise run copier-update` resolves the parent release it updates to.

    Runs the rendered scripts/copier_update.py's argument resolution against a
    stand-in parent. Every project gets the script, Template or Standard, since every
    project updates from a parent.
    """
    source = _stand_in_parent(tmp_path / "parent")
    script = _copier_update_script(rendered)
    answers_text = f"_commit: v1.0.0-3-gabc1234\n_src_path: {source.as_posix()}\n"

    cases = {
        "newest release": ([], "main", []),
        "within the major": (["--within-major"], "main", ["--vcs-ref=v1.10.0"]),
        "on a line": (["--pretend"], "release/3.x", ["--vcs-ref=v1.10.0", "--pretend"]),
        "explicit ref": (
            ["--within-major", "--vcs-ref=v2.0.0"],
            "main",
            ["--vcs-ref=v2.0.0"],
        ),
    }
    errors = [
        f"{name}: {result!r}, not {expected!r}"
        for name, (args, branch, expected) in cases.items()
        if (result := script.update_args(args, branch, answers_text)) != expected
    ]
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101


@pytest.mark.parametrize("answers", rendered_params())
def test_copier_update_report(rendered, answers, tmp_path):
    """Verify the Copier Update Check's report names a new major apart from the rest.

    Runs the rendered scripts/copier_update.py's report against a stand-in parent,
    from a version with newer releases in its major and a new major, one with only a
    new major, and one with only a newer release in its major.
    """
    source = _stand_in_parent(tmp_path / "parent")
    script = _copier_update_script(rendered)
    cases = {
        "v1.0.0": (
            (
                "v1.10.0 is the newest 1.x release",
                "--within-major",
                "v2.1.0 is a new major",
            ),
            (),
        ),
        "v1.10.0": (
            ("no newer 1.x release", "v2.1.0 is a new major"),
            ("--within-major",),
        ),
        "v2.0.0": (
            ("v2.1.0 is the newest 2.x release",),
            ("new major", "--within-major"),
        ),
    }
    errors = []
    for commit, (present, absent) in cases.items():
        text = script.report(f"_commit: {commit}\n_src_path: {source.as_posix()}\n")
        errors += [
            f"{commit}: no {part!r} in {text!r}" for part in present if part not in text
        ]
        errors += [f"{commit}: {part!r} in {text!r}" for part in absent if part in text]
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101


# The secrets CI reads; a job that reads one through Key Vault has to fetch it first.
_CI_SECRETS = ("APPRISE_URL", "GITHUB_COM_TOKEN", "CODECOV_TOKEN")


def _azdo_jobs(node):
    """Yield every job mapping in a parsed Azure Pipelines file, at any depth.

    Jobs can sit under stages and under `${{ if }}` keys, so this walks the whole tree.

    Yields:
        Each mapping with both `job` and `steps` keys.

    """
    if isinstance(node, dict):
        if "job" in node and "steps" in node:
            yield node
        for value in node.values():
            yield from _azdo_jobs(value)
    elif isinstance(node, list):
        for item in node:
            yield from _azdo_jobs(item)


def _check_github_key_vault(workflows: list[Path]) -> list[str]:
    """Check that GitHub workflows read secrets only from Key Vault, with an OIDC token.

    Returns:
        One error string per workflow or job that's wired wrong.

    """
    errors = []
    for path in workflows:
        text = path.read_text(encoding="utf-8")
        errors.extend(
            f"{path.name} reads secrets.{name} instead of Key Vault"
            for name in _CI_SECRETS
            if f"secrets.{name}" in text
        )
        workflow = yaml.safe_load(text)
        top = workflow.get("permissions") or {}
        for job_id, job in (workflow.get("jobs") or {}).items():
            uses_vault = any(
                step.get("uses") == "./.github/actions/key-vault-secrets"
                for step in job.get("steps") or []
            )
            permissions = job.get("permissions") or top
            if uses_vault and permissions.get("id-token") != "write":
                errors.append(f"{path.name}: job {job_id} lacks id-token: write")
    return errors


def _check_azdo_key_vault(pipelines: list[Path]) -> list[str]:
    """Check that each pipeline job reading a secret fetches it from Key Vault first.

    setup-mise.yml reads GITHUB_COM_TOKEN, so a job that includes it needs that too.

    Returns:
        One error string per job that's wired wrong.

    """
    errors = []
    for path in pipelines:
        for job in _azdo_jobs(yaml.safe_load(path.read_text(encoding="utf-8"))):
            body = yaml.safe_dump(job["steps"])
            needed = {name for name in _CI_SECRETS if f"$({name})" in body}
            if "templates/setup-mise.yml" in body:
                needed.add("GITHUB_COM_TOKEN")
            if not needed:
                continue
            first = job["steps"][0]
            fetched = (first.get("parameters") or {}).get("secrets") or {}
            where = f"{path.name}: job {job['job']}"
            if _AZDO_SETTINGS not in (job.get("variables") or []):
                errors.append(f"{where} doesn't include key-vault-settings.yml")
            if first.get("template") != "templates/key-vault-secrets.yml":
                errors.append(f"{where} doesn't start with Key Vault")
            elif missing := sorted(needed - set(fetched)):
                errors.append(f"{where} doesn't fetch {missing}")
            # A steps template can't read the job's variables in its own expressions, so
            # the job passes the vault settings in.
            errors.extend(
                f"{where} doesn't pass {key} as {value!r}"
                for key, value in _AZDO_VAULT_PARAMETERS.items()
                if (first.get("parameters") or {}).get(key) != value
            )
            # task.setvariable drops a secret's value, so a job variable maps each
            # secret's vault name to the name the pipeline's steps read.
            variables = job.get("variables") or []
            errors.extend(
                f"{where} doesn't map {name} to its vault variable"
                for name in fetched
                if {"name": name, "value": f"$({_vault_name_expression(name)})"}
                not in variables
            )
            errors.extend(
                f"{where} reads {name} from {value!r}"
                for name, value in fetched.items()
                if value != _vault_name_expression(name)
            )
    return errors


_AZDO_SETTINGS = {"template": "templates/key-vault-settings.yml"}
_AZDO_VAULT_PARAMETERS = {
    "vaultName": "${{ variables.KEY_VAULT_NAME }}",
    "serviceConnection": "${{ variables.KEY_VAULT_SERVICE_CONNECTION }}",
}
_GITHUB_SETTINGS = Path(".github", "actions", "key-vault-settings", "action.yml")
_AZDO_SETTINGS_PATH = Path(".azurepipelines", "templates", "key-vault-settings.yml")


def _vault_name_expression(name: str) -> str:
    """Return the expression a pipeline job uses for a secret's name in the vault.

    Returns:
        The settings file's override, falling back to the name with hyphens.

    """
    default = name.replace("_", "-")
    return f"${{{{ coalesce(variables.KEY_VAULT_SECRET_{name}, '{default}') }}}}"


def _fetched_secrets(dest: Path) -> set[str]:
    """Return every secret name a workflow or pipeline asks Key Vault for.

    Returns:
        The CI names, such as APPRISE_URL.

    """
    names = set()
    for path in (dest / ".github" / "workflows").glob("*.yml"):
        for job in (yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]).values():
            for step in job.get("steps") or []:
                if step.get("uses") == "./.github/actions/key-vault-secrets":
                    names.update(step["with"]["secrets"].split())
    for path in (dest / ".azurepipelines").glob("*.yml"):
        for job in _azdo_jobs(yaml.safe_load(path.read_text(encoding="utf-8"))):
            parameters = job["steps"][0].get("parameters") or {}
            names.update(parameters.get("secrets") or {})
    return names


def _check_key_vault_settings(dest: Path) -> list[str]:
    """Check that the settings file maps each secret CI fetches to its default name.

    Returns:
        One error string per missing or wrong entry.

    """
    azdo = (dest / ".azurepipelines").exists()
    path = dest / (_AZDO_SETTINGS_PATH if azdo else _GITHUB_SETTINGS)
    if not path.exists():
        return [f"{path} is missing"]
    settings = yaml.safe_load(path.read_text(encoding="utf-8"))
    if azdo:
        names = {
            key.removeprefix("KEY_VAULT_SECRET_"): value
            for key, value in settings["variables"].items()
        }
    else:
        lines = settings["outputs"]["secret-names"]["value"].splitlines()
        names = dict(line.split("=", 1) for line in lines)
    return [
        f"{path.name} doesn't map {name} to {name.replace('_', '-')}"
        for name in sorted(_fetched_secrets(dest))
        if names.get(name) != name.replace("_", "-")
    ]


def _check_key_vault_wiring(dest: Path, *, key_vault: bool) -> list[str]:
    """Check that each job reading a secret fetches it from Key Vault, or none does.

    Returns:
        One error string per job or file that's wired wrong.

    """
    workflows = sorted((dest / ".github" / "workflows").glob("*.yml"))
    pipelines = sorted((dest / ".azurepipelines").glob("*.yml"))
    if key_vault:
        return (
            _check_github_key_vault(workflows)
            + _check_azdo_key_vault(pipelines)
            + _check_key_vault_settings(dest)
        )
    vault_files = [
        dest / _GITHUB_SETTINGS,
        dest / _AZDO_SETTINGS_PATH,
        dest / ".github" / "actions" / "key-vault-secrets" / "action.yml",
        dest / ".azurepipelines" / "templates" / "key-vault-secrets.yml",
    ]
    errors = [f"{path} exists" for path in vault_files if path.exists()]
    errors.extend(
        f"{path.name} reads Key Vault"
        for path in [*workflows, *pipelines]
        if "key-vault-secrets" in path.read_text(encoding="utf-8")
    )
    return errors


@pytest.mark.parametrize("answers", rendered_params())
def test_key_vault_wiring(rendered, answers):
    """Verify each job that reads a secret fetches it from Key Vault, or none does."""
    key_vault = answers.get("secrets_store") == "Azure Key Vault"
    errors = _check_key_vault_wiring(rendered, key_vault=key_vault)
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101


_BEFORE_STAGE = re.compile(r"""_stage\s*==\s*["']before["']""")
_JINJA_KEYWORDS = {"and", "or", "not", "in", "is", "true", "false", "none"}


def test_before_migrations_read_no_answers(template_source):
    """Verify no before-stage migration's `when:` reads an answer.

    Copier renders a before-stage migration's `when:` without the project's answers, so
    a condition that reads one is always false and the migration never runs. Only
    Copier's own `_`-prefixed variables, such as `_stage`, are set there.
    """
    data = yaml.safe_load((template_source / "copier.yml").read_text(encoding="utf-8"))
    errors = []
    for migration in data.get("_migrations") or []:
        when = migration.get("when", "") if isinstance(migration, dict) else ""
        if not _BEFORE_STAGE.search(when):
            continue
        unquoted = re.sub(r"""(["']).*?\1""", "", when)
        answers = {
            name
            for name in re.findall(r"\b[A-Za-z_]\w*\b", unquoted)
            if not name.startswith("_") and name.lower() not in _JINJA_KEYWORDS
        }
        if answers:
            errors.append(f"{when!r} reads {sorted(answers)}")
    # S101: `assert` is the normal, expected way to fail a pytest test.
    assert not errors, "\n".join(errors)  # noqa: S101
