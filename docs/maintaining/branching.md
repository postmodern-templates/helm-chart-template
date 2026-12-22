# Branching

This project uses [GitHub Flow](https://docs.github.com/en/get-started/using-github/github-flow):
one long-lived branch, `main`, plus a short-lived branch for each change.
After a new major version ships, a maintenance line can keep releasing fixes for the previous
one; see [Maintenance Lines](#maintenance-lines).

## Branches

| Branch | Created by | Lives | Purpose |
| ------ | ---------- | ----- | ------- |
| `main` | Setup | Permanently | Everything that has merged; the source of every release |
| Any other name, such as `fix/login-timeout` | You | Until its pull request merges | One change |
| `renovate/*` | Renovate | Until its pull request merges | One dependency update |
| `knope/release` | The release workflow or pipeline | Rebuilt on each push to `main` | `main`'s release PR; see [Releasing](releasing.md) |
| `release/<major>.x`, such as `release/1.x` | You | While you support that major | A [maintenance line](#maintenance-lines) |
| `knope/release-<major>.x` | The release workflow or pipeline | Rebuilt on each push to its line | The line's release PR |

## Making a Change

- **`main` is always releasable.** Everything on it has passed PR Validation, and any push to
  it can become the next release.
  Nothing lands on `main` except through a pull request; see
  [Branch Protection](#branch-protection).
- **One change per branch, branched from the latest `main`.** Keep it short-lived: open the pull
  request early, merge it once it's green, and delete the branch.
- **Branches stay independent.** Branch from `main`, not from another unmerged branch, so pull
  requests can merge in any order. If `main` moves on, rebase onto it.
- **There are no `develop` or hotfix branches.** A fix for something already released is just
  another branch from `main`.

A change goes through these steps:

1. Branch from the latest `main`.
1. Commit, with each message a [Conventional Commit](https://www.conventionalcommits.org/)
   (`type: summary`). The prek hooks lint and format each commit; see
   [Development](development.md).
1. Push the branch and open a pull request into `main`, titled as a Conventional Commit. PR
   Validation runs on it and has to pass before it can merge.
1. Merge it; on GitHub, it's squash-merged, so its title becomes the commit message on
   `main`.
1. The merge updates the release PR. Whenever you're ready, merge that to publish everything
   that has merged since the last release.

## Maintenance Lines

A maintenance line is a branch, `release/<major>.x`, that releases fixes for an older major
version after a newer one ships. Start one only when people on that major need fixes and
can't move to the new one yet; each line is another branch to backport to, review, and release.

A line takes fixes only. New features and breaking changes go to `main`, and the line's release
PR fails if its commits would bump past its major; see
[Releasing from a Line](releasing.md#releasing-from-a-line).

### Starting a Line

Run `mise run start-release-line` with the major version the line maintains, such as:

```bash
mise run start-release-line 1
```

It pushes `release/1.x` at that major's newest release, without changing your checkout.
On Azure DevOps, it also adds PR Validation as a required policy, and the bypass
permission `main` has, for every `release/*` branch, the first time a line starts; that needs
`az login` and the azure-devops extension.

### Backporting a Fix

Fix `main` first, then bring the fix to the line. That keeps the fix in every later release,
and keeps any `_migrations` step it adds to `copier.yml` running for projects that update
straight past the line's release.

Once the fix has merged to `main`, set the line's major and the fix's commit on `main`:

=== "Bash/Zsh/etc"

    ```bash
    MAJOR=1
    COMMIT=<commit>
    ```

=== "PowerShell"

    ```powershell
    $MAJOR = 1
    $COMMIT = "<commit>"
    ```

Then branch from the line, cherry-pick the fix, and push the branch:

```bash
git fetch origin
git switch -c "backport/$MAJOR.x-$COMMIT" "origin/release/$MAJOR.x"
git cherry-pick -x "$COMMIT"
git push --set-upstream origin HEAD
```

`-x` records the original commit in the message. If the cherry-pick conflicts, resolve it as
for any merge. Open a pull request into `release/<major>.x`, not `main`, with the fix's original
title. Merging it updates the line's release PR.
When a generated project later updates from the line's release to a newer major, its changesets
leave out the fixes the line already shipped, matched by that title.

A bug that exists only on the line, because `main` has since changed that code, gets its fix in
a pull request straight into the line.

### Retiring a Line

When you stop supporting a major, stop merging into its line and say so in that major's docs or
changelog. Leave the branch in place, so later readers can still find it. On GitHub, branch protection
blocks deleting it anyway.

### Updating a Line from the Parent Template

On a line, `mise run copier-update` updates to the parent template's newest release in the
major the line is on, not across a major: a new parent major can break the line. Take a new
parent major on `main`. See [Updating from the Parent Template](updating-from-template.md).

### Projects Generated from a Line

Projects generated from this template update the same way: `mise run copier-update` moves to
the newest release, across majors, and `mise run copier-update --within-major` stays in the
major the project is on. On a project's own maintenance line, staying in the major is the
default, so a template generated from this one keeps its line on this template's line by
updating it there, then releasing it.

## Branch Protection

On GitHub, a ruleset in `.github/settings.yml` protects `main` and every `release/*` branch:

- A change lands only through a pull request.
- The PR Validation `tests` check has to pass on the pull request, and the branch has to be up to
  date with its base first.
- Force-pushes and deletion are blocked.
- Repository admins can merge without waiting for the requirements, through the pull request
  only.

On Azure DevOps, branch policies on `main` require a pull request that passes PR
Validation, and Project Administrators can bypass them when completing one; see
[Manual Repo Settings](../reference/manual-repo-settings.md).
`mise run start-release-line` adds the same policy and permission for every `release/*` branch.
