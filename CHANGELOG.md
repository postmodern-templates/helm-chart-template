# Changelog

## 0.3.1 (2026-12-25)

### Features

- let projects skip Renovate PRs for parent-template dependencies ([postmodern-templates/repo-template#1389](https://github.com/postmodern-templates/repo-template/issues/1389))
- let Standard projects skip release tooling ([postmodern-templates/repo-template#1399](https://github.com/postmodern-templates/repo-template/issues/1399))
- let CI read secrets from Azure Key Vault ([postmodern-templates/repo-template#1400](https://github.com/postmodern-templates/repo-template/issues/1400))
- add a None choice to zensical_target ([postmodern-templates/repo-template#1403](https://github.com/postmodern-templates/repo-template/issues/1403))
- let descendant templates turn on Ruff for their projects ([postmodern-templates/repo-template#1424](https://github.com/postmodern-templates/repo-template/issues/1424))
- hold Renovate updates until releases are a week old ([postmodern-templates/repo-template#1427](https://github.com/postmodern-templates/repo-template/issues/1427))
- open Renovate PRs for vulnerable pins via OSV ([postmodern-templates/repo-template#1428](https://github.com/postmodern-templates/repo-template/issues/1428))
- turn on Dependabot alerts for GitHub projects ([postmodern-templates/repo-template#1430](https://github.com/postmodern-templates/repo-template/issues/1430))
- add malware alerts to the GitHub setup checklist ([postmodern-templates/repo-template#1433](https://github.com/postmodern-templates/repo-template/issues/1433))
- replace actionlint with jactionlint ([postmodern-templates/repo-template#1435](https://github.com/postmodern-templates/repo-template/issues/1435))
- flag abandoned dependencies in Monthly Maintenance ([postmodern-templates/repo-template#1437](https://github.com/postmodern-templates/repo-template/issues/1437))
- run jactionlint's default profile ([postmodern-templates/repo-template#1438](https://github.com/postmodern-templates/repo-template/issues/1438))
- credit the author in All Contributors on first copy ([postmodern-templates/repo-template#1439](https://github.com/postmodern-templates/repo-template/issues/1439))
- run every prek hook when a tool pin or config changes ([postmodern-templates/repo-template#1443](https://github.com/postmodern-templates/repo-template/issues/1443))
- group Renovate's Actions, linter, and test dependency updates ([postmodern-templates/repo-template#1448](https://github.com/postmodern-templates/repo-template/issues/1448))
- lock mise tools and install them --locked in CI ([postmodern-templates/repo-template#1466](https://github.com/postmodern-templates/repo-template/issues/1466))
- relock mise on Renovate branches ([postmodern-templates/repo-template#1467](https://github.com/postmodern-templates/repo-template/issues/1467))
- self-host the docs site's Google Fonts ([postmodern-templates/repo-template#1476](https://github.com/postmodern-templates/repo-template/issues/1476))
- pin Renovate's Dependency Dashboard issue on GitHub ([postmodern-templates/repo-template#1477](https://github.com/postmodern-templates/repo-template/issues/1477))
- audit pinned tool versions in the Repo Health Check ([postmodern-templates/repo-template#1478](https://github.com/postmodern-templates/repo-template/issues/1478))
- stage formatter fixes in the commit that triggers them ([postmodern-templates/repo-template#1479](https://github.com/postmodern-templates/repo-template/issues/1479))
- add prek's shebang and executable-bit hooks ([postmodern-templates/repo-template#1482](https://github.com/postmodern-templates/repo-template/issues/1482))
- make template update alerts optional ([postmodern-templates/repo-template#1483](https://github.com/postmodern-templates/repo-template/issues/1483))
- add GitHub topics to Template projects ([postmodern-templates/repo-template#1484](https://github.com/postmodern-templates/repo-template/issues/1484))
- scan commits for secrets with betterleaks ([postmodern-templates/repo-template#1493](https://github.com/postmodern-templates/repo-template/issues/1493))
- release fixes from release/<major>.x maintenance branches ([postmodern-templates/repo-template#1494](https://github.com/postmodern-templates/repo-template/issues/1494))
- add a start-release-line task that starts a maintenance line ([postmodern-templates/repo-template#1503](https://github.com/postmodern-templates/repo-template/issues/1503))
- let copier-update stay within the parent template's major ([postmodern-templates/repo-template#1504](https://github.com/postmodern-templates/repo-template/issues/1504))
- separate a new parent major from same-major update notices ([postmodern-templates/repo-template#1506](https://github.com/postmodern-templates/repo-template/issues/1506))
- let a template drop Azure DevOps with template_offers_azdo ([postmodern-templates/repo-template#1507](https://github.com/postmodern-templates/repo-template/issues/1507))

### Fixes

- name the Azure DevOps project by ID in pipeline REST calls ([postmodern-templates/repo-template#1356](https://github.com/postmodern-templates/repo-template/issues/1356))
- widen the Renovate schedule to the whole of the 1st ([postmodern-templates/repo-template#1358](https://github.com/postmodern-templates/repo-template/issues/1358))
- put mise's install directory on PATH for Azure Pipelines ([postmodern-templates/repo-template#1359](https://github.com/postmodern-templates/repo-template/issues/1359))
- configure rumdl for 0.3's list spacing and pre-Knope changelogs ([postmodern-templates/repo-template#1391](https://github.com/postmodern-templates/repo-template/issues/1391))
- list mise's python package name in the parent-dependencies rule ([postmodern-templates/repo-template#1396](https://github.com/postmodern-templates/repo-template/issues/1396))
- pass Key Vault settings into the Azure Pipelines steps template ([postmodern-templates/repo-template#1407](https://github.com/postmodern-templates/repo-template/issues/1407))
- pin integration test runs to the commit they start at ([postmodern-templates/repo-template#1408](https://github.com/postmodern-templates/repo-template/issues/1408))
- map Key Vault secrets to pipeline names with job variables ([postmodern-templates/repo-template#1409](https://github.com/postmodern-templates/repo-template/issues/1409))
- leave the setup checklist out of the Key Vault test summary ([postmodern-templates/repo-template#1411](https://github.com/postmodern-templates/repo-template/issues/1411))
- group pytest's two Renovate dependency names ([postmodern-templates/repo-template#1418](https://github.com/postmodern-templates/repo-template/issues/1418))
- run Python tools on mise's pinned Python ([postmodern-templates/repo-template#1419](https://github.com/postmodern-templates/repo-template/issues/1419))
- skip Python x.y.0 releases for the mise pin ([postmodern-templates/repo-template#1421](https://github.com/postmodern-templates/repo-template/issues/1421))
- rebase Renovate PRs only on conflict ([postmodern-templates/repo-template#1422](https://github.com/postmodern-templates/repo-template/issues/1422))
- give the mise Python pin its own Renovate branch ([postmodern-templates/repo-template#1425](https://github.com/postmodern-templates/repo-template/issues/1425))
- drop redundant dependencyDashboard setting ([postmodern-templates/repo-template#1426](https://github.com/postmodern-templates/repo-template/issues/1426))
- show the full version in Renovate major-update titles ([postmodern-templates/repo-template#1429](https://github.com/postmodern-templates/repo-template/issues/1429))
- stop Renovate raising mise's min_version to each release ([postmodern-templates/repo-template#1440](https://github.com/postmodern-templates/repo-template/issues/1440))
- skip the PR title check on Renovate PRs ([postmodern-templates/repo-template#1446](https://github.com/postmodern-templates/repo-template/issues/1446))
- upload the Pages artifact in its own job before deploying ([postmodern-templates/repo-template#1447](https://github.com/postmodern-templates/repo-template/issues/1447))
- give each grouped Renovate update its own Dependency-Update footer ([postmodern-templates/repo-template#1451](https://github.com/postmodern-templates/repo-template/issues/1451))
- feed grep a here-string in the release version checks ([postmodern-templates/repo-template#1452](https://github.com/postmodern-templates/repo-template/issues/1452))
- skip the project's own Pages site in lychee ([postmodern-templates/repo-template#1454](https://github.com/postmodern-templates/repo-template/issues/1454))
- skip changes a prerelease shipped in template-update changesets ([postmodern-templates/repo-template#1455](https://github.com/postmodern-templates/repo-template/issues/1455))
- let Abandoned Dependencies find the issues it opened ([postmodern-templates/repo-template#1462](https://github.com/postmodern-templates/repo-template/issues/1462))
- let lychee ride out rate limits and brief server errors ([postmodern-templates/repo-template#1469](https://github.com/postmodern-templates/repo-template/issues/1469))
- relock mise after an update instead of merging its lockfiles ([postmodern-templates/repo-template#1471](https://github.com/postmodern-templates/repo-template/issues/1471))
- approve PR Validation's held run after relocking instead of dispatching ([postmodern-templates/repo-template#1472](https://github.com/postmodern-templates/repo-template/issues/1472))
- have each prek hook install only its own tool ([postmodern-templates/repo-template#1480](https://github.com/postmodern-templates/repo-template/issues/1480))
- install and run mike only for versioned GitHub Pages docs ([postmodern-templates/repo-template#1485](https://github.com/postmodern-templates/repo-template/issues/1485))
- lock zensical's dependency graph apart from mike ([postmodern-templates/repo-template#1486](https://github.com/postmodern-templates/repo-template/issues/1486))
- require mise 2026.12.10, whose lockfiles don't change on install ([postmodern-templates/repo-template#1488](https://github.com/postmodern-templates/repo-template/issues/1488))
- replace archived pytest-azurepipelines with JUnit results ([postmodern-templates/repo-template#1489](https://github.com/postmodern-templates/repo-template/issues/1489))
- sync root renovate.json's zensical group ([postmodern-templates/repo-template#1491](https://github.com/postmodern-templates/repo-template/issues/1491))
- stop flagging jinja2 and its extensions as abandoned ([postmodern-templates/repo-template#1492](https://github.com/postmodern-templates/repo-template/issues/1492))
- let the Repo Health Check integration check pass audit findings ([postmodern-templates/repo-template#1495](https://github.com/postmodern-templates/repo-template/issues/1495))
- move ryl's result cache under .cache ([postmodern-templates/repo-template#1496](https://github.com/postmodern-templates/repo-template/issues/1496))
- run the Dependabot alerts and topics migrations after the update ([postmodern-templates/repo-template#1498](https://github.com/postmodern-templates/repo-template/issues/1498))
- let verify-update rerun after a run that stopped partway ([postmodern-templates/repo-template#1500](https://github.com/postmodern-templates/repo-template/issues/1500))
- protect release/* only in projects that publish releases ([postmodern-templates/repo-template#1502](https://github.com/postmodern-templates/repo-template/issues/1502))
- list only a line's unshipped changes when it updates to a new major ([postmodern-templates/repo-template#1505](https://github.com/postmodern-templates/repo-template/issues/1505))
- keep start_release_line's pipeline name short for long repo names ([postmodern-templates/repo-template#1508](https://github.com/postmodern-templates/repo-template/issues/1508))
- run Prepare Release PR when a push creates a release line ([postmodern-templates/repo-template#1509](https://github.com/postmodern-templates/repo-template/issues/1509))
- let the Azure DevOps integration test see runs still in progress ([postmodern-templates/repo-template#1510](https://github.com/postmodern-templates/repo-template/issues/1510))
- find a release/* branch policy when listing Azure DevOps policies ([postmodern-templates/repo-template#1511](https://github.com/postmodern-templates/repo-template/issues/1511))
- wait for the first PR run before pushing again in the AzDO test ([postmodern-templates/repo-template#1512](https://github.com/postmodern-templates/repo-template/issues/1512))
- find a step's log when GitHub's archive lacks per-step files ([postmodern-templates/repo-template#1513](https://github.com/postmodern-templates/repo-template/issues/1513))
- limit PR link checks to changed files unless lychee changes ([postmodern-templates/repo-template#1514](https://github.com/postmodern-templates/repo-template/issues/1514))
- retry failed az polls in the AzDO integration test ([postmodern-templates/repo-template#1516](https://github.com/postmodern-templates/repo-template/issues/1516))
- keep a project's README images through template updates ([postmodern-templates/repo-template#1520](https://github.com/postmodern-templates/repo-template/issues/1520))
- keep removed README images from coming back on update ([postmodern-templates/repo-template#1523](https://github.com/postmodern-templates/repo-template/issues/1523))
- retry gh and az calls that fail with a transient error ([postmodern-templates/repo-template#1526](https://github.com/postmodern-templates/repo-template/issues/1526))
- requeue PR Validation when a merge to main expires its result ([postmodern-templates/repo-template#1528](https://github.com/postmodern-templates/repo-template/issues/1528))
- let the Key Vault integration test pass a descendant's answers ([postmodern-templates/repo-template#1529](https://github.com/postmodern-templates/repo-template/issues/1529))

## 0.3.0 (2026-11-02)

### Breaking Changes

- Releases publish the chart through Knope's release flow,
signing in with federated identity and a registry access token.
acr_login_method is gone: give the Azure DevOps service connection's
identity AcrPush on the registry. GitHub projects need the setup under
Prerequisites > Helm Chart Publishing.

#### Update to parent template 0.8.3

Replaces Trunk, release-please, and the Invoke tasks with mise, prek, and Knope, and restructures the workflows and docs. See the [parent's upgrade guide](https://postmodern-templates.github.io/repo-template/latest/maintaining/upgrading-from-0x/).

### Features

- publish charts to ACR from GitHub and Azure DevOps (#68)
- let the Helm integration test publish to an existing registry (#69)

### Fixes

- pull gh actions bot from all-contributors
- render as an extensible template
- match GitHub's OIDC subject in Helm chart publishing setup (#70)
- list Helm test apps without a filter cmd.exe misparses (#71)
- delete Helm test registries by name and finish cleanup past failures (#72)
- delete Helm test Azure resources before their service connection (#73)

## 0.2.0 (2024-10-23)


### Features

* Add basic helm chart source ([38d95b0](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/38d95b0e2e90fc3194e6c65a592b374af81280cf))
* Add deployment for azure devops ([e2c4d79](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/e2c4d79f02fdf4f4c1782cd4244bfac73016eadb))
* Apply parent template v0.3.0 ([86b7bc8](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/86b7bc8faab2c75a13f49977b99329476e8dcddc))
* Initialize project ([98fc4ac](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/98fc4aca26ad3d0e9da19030de564b8243a1c9fc))


### Bug Fixes

* Bad indentation in copier.yml tasks ([6c392b9](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/6c392b9b75c9f8d638c7f1a6c4c733d27ea2ca5b))
* Close unbalanced if in standard release pipeline ([a03df81](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/a03df81d4457e683892afa85242fb73fc0543303))
* Copy workflow doc into template ([fc00ab6](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/fc00ab634aaca5b6b9090e33f0745ec59235ea3c))
* Release tagging in standard azdo release pipeline ([1de67d6](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/1de67d6099382f361daac93a7fd6e86f4b0aaf6a))
* Remove bad subtemplate ([aac427d](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/aac427d68785c06c35ac966fccf2961b77be05a1))
* Remove special characters from acr_login_method question ([be890f9](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/be890f9e9f5504d8594dd5b0f1d3796020430cb3))
* Remove unneeded tarball ([b15c3c7](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/b15c3c7c16b9c83bc741d0486923cb58c03b372f))
* Restore missing endraw in template copier.yml ([f8e81c2](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/f8e81c2ecd80597a6845e96db493b58c9e0bc76c))
* Supply fqdn for acr where needed ([4268e39](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/4268e398cd9554f21d36f75df9b1467a533fd8eb))
* Sync root copier.yml into template ([5519144](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/5519144f408cda48b81e10f81377ddb2e709af49))


### Miscellaneous Chores

* Release v0.2.0 ([8e09aa1](https://github.com/natescherer/postmodern-helm-chart-copiertemplate/commit/8e09aa1c752da0084893c4f67a2afa5be54f7c90))
