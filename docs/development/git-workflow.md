# Git Workflow — SecureOps BNG

## 1. Purpose

This document defines the Git branching strategy, branch naming conventions, commit standards, and Pull Request workflow used by SecureOps BNG.

The project follows **Git Flow** to maintain a stable production branch and a controlled integration workflow.

## 2. Branching Strategy

### 2.1 Main Branches

| Branch | Purpose |
|---|---|
| `main` | Stable and production-ready code. |
| `develop` | Integration branch for completed features. |

Rules:
- Direct commits to `main` and `develop` are prohibited.
- All changes must be submitted through Pull Requests.
- `main` must always contain stable code.
- `develop` is the integration branch for ongoing development.

### 2.2 Supporting Branches

| Branch Type | Purpose | Target |
|---|---|---|
| `feature/*` | New functionality | `develop` |
| `bugfix/*` | Non-production bug fixes | `develop` |
| `release/*` | Release preparation | `main` |
| `hotfix/*` | Critical production fixes | `main` |

Release branches must be merged back into `develop` after release.

Hotfix branches must be merged into both `main` and `develop`.

## 3. Branch Naming Convention

Every working branch must reference:
- A valid Jira issue key.
- The affected service or project scope.
- A short description of the task.

Format:

`<type>/<JIRA-KEY>-<service>-<description>`

Examples:

```text
feature/SEC-101-identity-service-agent-auth
feature/SEC-102-scan-orchestration-create-job
feature/SEC-103-vulnerability-service-deduplication
feature/SEC-104-risk-service-cvss-scoring
bugfix/SEC-105-api-gateway-jwt-validation
feature/SEC-106-secureops-web-scan-dashboard
```

For cross-service tasks:

```text
feature/SEC-044-cross-service-git-workflow
```

Rules:
- Use lowercase letters.
- Separate words with hyphens.
- Never use spaces.
- Never invent Jira issue keys.
- Each branch must correspond to an existing Jira issue.
- Permanent branches (`main` and `develop`) are exempt from Jira-specific naming.

## 4. Service Ownership

Each task must identify the responsible service or project scope.

| Team | Responsibilities |
|---|---|
| Backend | API Gateway and backend microservices |
| Frontend | React Web application |
| Agent | Java Scanner Agent and scanner execution |
| DevOps | CI/CD, Docker, Kubernetes, infrastructure and observability |
| Security | Security policies, threat models and security testing |

Even when development is performed by one person, tasks and branches must respect service ownership boundaries.

## 5. Commit Message Convention

SecureOps BNG follows Conventional Commits.

Format:

`<type>(<scope>): <description>`

Examples:

```text
feat(identity-service): implement agent authentication
fix(api-gateway): correct JWT validation
docs(cross-service): document Git workflow
chore(devops): configure development environment
test(vulnerability-service): add deduplication tests
refactor(risk-service): simplify risk calculation
```

Common commit types:

| Type | Usage |
|---|---|
| `feat` | New functionality |
| `fix` | Bug fix |
| `docs` | Documentation changes |
| `chore` | Maintenance and configuration |
| `test` | Tests |
| `refactor` | Code restructuring |
| `ci` | CI/CD changes |
| `build` | Build system changes |

Commit messages must be clear, concise and written in English.

## 6. Pull Request Workflow

### 6.1 Feature and Bugfix Workflow

1. Start from the latest `develop`.
2. Create a Jira-linked working branch.
3. Implement the task.
4. Run relevant tests and quality checks.
5. Push the branch to GitHub.
6. Open a Pull Request targeting `develop`.
7. Complete Code Review.
8. Resolve all requested changes.
9. Merge after all required checks pass.

### 6.2 Release Workflow

1. Create a `release/*` branch from `develop`.
2. Perform stabilization and release validation.
3. Open a Pull Request targeting `main`.
4. Merge after approval and successful checks.
5. Tag the release.
6. Merge the release branch back into `develop`.

### 6.3 Hotfix Workflow

1. Create a `hotfix/*` branch from `main`.
2. Implement the critical fix.
3. Run relevant tests.
4. Open a Pull Request targeting `main`.
5. Merge after approval and successful checks.
6. Merge the fix back into `develop`.

## 7. Pull Request Standards

Every Pull Request must include:

- Related Jira issue key.
- Clear description of the change.
- Affected service or scope.
- Testing evidence.
- Screenshots when relevant for frontend changes.
- Documentation updates when required.

PR title format:

`[SEC-XXX] Short description`

Example:

`[SEC-044] Document Git Flow workflow`

## 8. Code Review and Quality Gates

Before merging:

- CI pipeline must pass.
- Relevant automated tests must pass.
- No unresolved review comments.
- No committed secrets, credentials or sensitive customer data.
- No known critical security issues introduced by the change.
- Documentation must be updated when necessary.

For team development, at least one independent reviewer must approve the Pull Request.

For solo development, the author must still use a Pull Request and complete the available automated checks and self-review. Branch protection should enforce the checks that are technically available.

## 9. Merge Strategy

- Feature and bugfix branches are merged into `develop`.
- Release branches are merged into `main` and back into `develop`.
- Hotfix branches are merged into `main` and `develop`.
- Prefer **Squash and Merge** for feature and bugfix Pull Requests to keep the target branch history readable.
- Preserve release and hotfix history where necessary.

## 10. Security Rules

- Never commit passwords, API keys, access tokens or private certificates.
- Use environment variables and approved secrets-management solutions.
- Never include customer source code or confidential scan results in the public repository.
- Keep `.gitignore` updated.
- Review dependencies and security checks before merging.

## 11. Workflow Summary

```text
main
  |
  +---- develop
           |
           +---- feature/SEC-XXX-service-description
           |         |
           |         +---- Pull Request → develop
           |
           +---- bugfix/SEC-XXX-service-description
           |         |
           |         +---- Pull Request → develop
           |
           +---- release/SEC-XXX-release-version
           |         |
           |         +---- Pull Request → main
           |         +---- Merge back → develop
           |
           +---- hotfix/SEC-XXX-service-description
                     |
                     +---- Pull Request → main
                     +---- Merge back → develop
```

## 12. Document Maintenance

This document is maintained as part of the SecureOps BNG development standards.

Any change to the branching strategy must be reviewed and documented before adoption.

---

**Project:** SecureOps BNG  
**Document:** Git Workflow  
**Status:** Initial Version  
**Strategy:** Git Flow