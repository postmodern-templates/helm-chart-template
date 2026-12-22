# Secret Management

CI never keeps credentials in the repo: it reads them at run time from a secret store. This
project's CI reads the secrets below;
[Secrets and Tokens](../reference/token-permissions.md#secrets) says what each one is for and
how to get its value.

| Secret | Read by |
| --- | --- |
| `APPRISE_URL` | Monthly Maintenance, to notify when a template update is available (with `template_update_alerts`); on Azure DevOps, also its Renovate job and the docs pipeline |
| `GITHUB_COM_TOKEN` | (Azure DevOps only) Every pipeline, for github.com downloads and lookups |
| `CODECOV_TOKEN` | (GitHub with `code_coverage` only) PR Validation, to upload coverage |

## Where CI Reads Them

The [`secrets_store`](../reference/template-questions.md#secrets_store-platform-secrets-azure-key-vault)
answer picks where CI reads its secrets:

- [Platform Secrets](platform-secrets.md) (the default): GitHub Actions secrets or Azure
  Pipelines secret variables, which `mise run provision-secrets` sets.
- [Azure Key Vault](azure-key-vault.md): a vault CI reads at run time through a federated
  identity, so neither platform stores an Azure credential.

## Keeping Secrets Out of the Repo

A [betterleaks](https://github.com/betterleaks/betterleaks) prek hook scans every file a commit
changes and stops the commit if it finds a credential. PR Validation runs the same hook on
every file a PR changes, so it also catches a commit made with `--no-verify`. The hook works
offline: it never sends a finding to a provider to check whether it's live.

To let a finding through, such as a fake key in a test, add `betterleaks:allow` anywhere on its
line, usually in a comment. Never allow a real credential: revoke it and remove it from the file.

Public GitHub repos also get secret scanning with push protection, which blocks a push
containing a credential GitHub recognizes. Private GitHub repos need a paid GitHub
Secret Protection license for it, and Azure DevOps a paid GitHub Advanced Security for Azure
DevOps license, so the hook is their only scanning.
