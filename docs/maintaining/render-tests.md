# Render Tests

The render tests check this template without contacting GitHub or Azure DevOps: each renders the
template into a temporary directory with a set of answers and checks the output. PR Validation
runs them on every PR, and `mise run test` runs them locally. What needs a real repo, such as
whether a workflow runs, is left to [integration testing](integration-testing/index.md).

Most tests run once per entry in `tests/answer_matrix.py`'s `ANSWER_MATRIX`, a set of answer
combinations chosen to use every value of every question at least once. `INVALID_ANSWER_MATRIX`
lists combinations the questions' validators must reject.

## `tests/test_render.py`

| Test | Checks |
| --- | --- |
| `test_render_combination` | Each `ANSWER_MATRIX` entry renders, and the output passes every structural check (below) |
| `test_update_from_last_tag` | A copy at this repo's last release tag updates to the current template, and the result passes the same checks |
| `test_update_from_prerelease` | A copy at a prerelease updates with no `--vcs-ref`, as the `copier-update` task does |
| `test_update_from_release_line` | A copy at a maintenance line's release updates to a newer major on main, and its changesets list main's changes since the line branched, less the fixes the line already backported |
| `test_author_prestaged_as_contributor` | A public project's first copy credits its author in `.all-contributorsrc` and README.md |
| `test_leaf_fold_keeps_output` | A leaf template's folded `template/` renders the same Standard project as this template |
| `test_github_only_fold_keeps_output` | A GitHub-only template's folded `template/` renders the same GitHub Standard project as this template |
| `test_nested_template` | A Template child copies with its tasks, and a project copies from that child; a leaf child and a GitHub-only child also get folded gates and pass their own suite |

The structural checks, in `_check_all()`:

| Check | Function |
| --- | --- |
| Every TOML, JSON, and YAML file parses | `_check_structured_files()` |
| Workflows pass jactionlint | `_check_jactionlint()` |
| TOML passes tombi | `_check_tombi()` |
| Markdown passes rumdl | `_check_rumdl()` |
| `.github/settings.yml` passes gh-settings' validation | `_check_gh_settings()` |
| The docs build with Zensical | `_check_zensical_build()` |
| Links resolve, checked by lychee | `_check_lychee()` |

## `tests/test_content.py`

Checks the rendered content and config agree with each other, per `ANSWER_MATRIX` entry.

| Test | Checks |
| --- | --- |
| `test_nav_completeness` | `zensical.toml`'s nav and the `docs/` tree list the same pages |
| `test_hook_tools_available` | Every prek hook's tool is installed by mise |
| `test_prek_pins_renovate_can_update` | Every prek hook is local or builtin, so `mise.toml` pins its tool where Renovate can update it |
| `test_github_only_template_omits_azdo` | A template whose projects are always on GitHub (`template_offers_azdo: false`) documents GitHub alone in its README and docs |
| `test_python_lint_clean` | Every Python file passes the render's own `ruff check` and `ruff format` |
| `test_azdo_pipelines_registered` | Every Azure Pipelines file has a matching `_tasks` entry that registers it |
| `test_azdo_api_urls_use_project_id` | Azure Pipelines REST calls name the project by ID, not by name |
| `test_renovate_parent_dependencies_listed` | Renovate's parent-dependencies rule lists every dependency the template pins |
| `test_no_release_tooling_without_releases` | A project that doesn't publish releases gets no release tooling, no mike, and no maintenance-line wiring or docs |
| `test_release_lines_wired` | A project that publishes releases, Template or Standard, runs its release workflows or pipeline on `release/*`, protects those branches on GitHub, leaves the release branch and PR out of `knope.toml`, has a `start-release-line` task, and documents maintenance lines |
| `test_cli_retries_transient_errors` | A Template project's integration-test scripts retry a `gh` or `az` call that fails with a 5xx or 499 response or a dropped connection, and no other failure |
| `test_azdo_requeues_expired_pr_policy` | A Template project's Azure DevOps integration test queues a new PR Validation build when a merge to main expires the last one's result, once per stale build |
| `test_key_vault_passes_data_answers` | A Template project's Key Vault integration test adds each `--data QUESTION=ANSWER` answer to its test repo's copy, after the Key Vault one, and rejects a malformed one |
| `test_copier_update_stays_within_major` | Every project's `scripts/copier_update.py` updates to the newest parent release by default, to the newest in the parent's current major with `--within-major` or on a `release/<major>.x` branch, and to an explicit `--vcs-ref` as given |
| `test_copier_update_report` | Every project's `scripts/copier_update.py --report`, the Copier Update Check's notification body, names the newest release in the current parent major apart from a new major |
| `test_key_vault_wiring` | Each job that reads a secret fetches it from Key Vault, or none does |
| `test_before_migrations_read_no_answers` | No before-stage migration's `when:` reads an answer, which Copier leaves unset there |

## `tests/test_validators.py`

| Test | Checks |
| --- | --- |
| `test_invalid_combination_rejected` | Each `INVALID_ANSWER_MATRIX` entry is rejected with its expected error |

## `tests/test_answer_matrix_coverage.py`

| Test | Checks |
| --- | --- |
| `test_answer_matrix_covers_all_choices` | Every choice of every question appears in some `ANSWER_MATRIX` entry |
| `test_warn_on_unanswered_required_questions` | Warns about a question with no default that no entry answers |

## `tests/test_helm.py`

Checks the chart and release automation this template gives its Standard projects, which are
charts.

| Test | Checks |
| --- | --- |
| `test_knope_versions_the_chart` | Knope's `versioned_files` regex finds `Chart.yaml`'s `version` line, and nothing else such as `appVersion`, at the version Knope starts from |
| `test_release_dispatches_chart_publish` | A GitHub project's release workflow dispatches Helm (Auto): Publish Release Chart, with `actions: write`, and that workflow pushes to the configured registry path with `id-token: write` |
| `test_release_pipeline_triggers_chart_publish` | An Azure DevOps project's chart pipeline follows the release pipeline by its registered name, and pushes to the configured registry path through `acr_service_connection` |
| `test_helm_tasks_pass_only_known_flags` | A Template project's Helm integration-test tasks pass only flags the script accepts, with the Azure DevOps pair only where the template covers Azure DevOps |
