# PostgreSQL Database Provisioning

## 1. Overview

This document records the PostgreSQL database provisioning completed for SecureOps BNG under roadmap task **T-009**.

The setup uses PostgreSQL 17 through the Docker Compose infrastructure.

- Docker image: `postgres:17-alpine`
- Verified PostgreSQL server version: `17.10`
- Host binding: `127.0.0.1:15432`
- Persistent Docker volume: `secureops-postgres-data`
- Bootstrap database role: `secureops`

## 2. Database and Role Mapping

Eleven service-specific databases and login roles were created.

| Service | Database | Database Owner |
|---|---|---|
| Identity | `secureops_identity` | `identity_user` |
| Project | `secureops_project` | `project_user` |
| Integration | `secureops_integration` | `integration_user` |
| Agent | `secureops_agent` | `agent_user` |
| Scan | `secureops_scan` | `scan_user` |
| Finding | `secureops_finding` | `finding_user` |
| Risk | `secureops_risk` | `risk_user` |
| Remediation | `secureops_remediation` | `remediation_user` |
| Notification | `secureops_notification` | `notification_user` |
| Reporting | `secureops_reporting` | `reporting_user` |
| Audit | `secureops_audit` | `audit_user` |

Each service database has its own dedicated login role.

## 3. Security Configuration

- Each service role has a unique password configured interactively.
- Service roles do not have `SUPERUSER`, `CREATEDB`, or `CREATEROLE` privileges.
- The existing `secureops` role is retained as the administrative bootstrap account.
- Administrative privileges are reserved for database initialization and setup.
- Passwords and other real credentials must never be committed to Git.
- The local `.env` file remains excluded from version control.

## 4. Database Isolation

Each service owns its dedicated database.

Services must not directly read from or write to another service's database. Cross-service communication and data access must follow the APIs and events defined by the project architecture.

No cross-database foreign keys are introduced.

## 5. Verification

Database ownership was verified using:

```sql
SELECT
    datname,
    pg_catalog.pg_get_userbyid(datdba) AS owner
FROM pg_database
WHERE datname LIKE 'secureops_%'
ORDER BY datname;
```

**Verification result:** 11 service databases were returned, each with its expected owner.

Service roles were also inspected to verify that they do not have elevated global privileges.

## 6. Schema Management

No application tables or schemas were created as part of T-009.

Database schema creation and versioning will be handled later through Flyway migrations within the respective services.

## 7. Task Outcome

The following provisioning work is complete:

- [x] Create 11 service-specific PostgreSQL databases.
- [x] Create 11 dedicated service login roles.
- [x] Assign the correct database owner to each database.
- [x] Verify database ownership.
- [x] Verify service-role privilege restrictions.
- [x] Preserve the existing bootstrap role and database.
- [x] Keep application schema creation for the Flyway migration stage.

**Status:** Database provisioning completed for T-009.
