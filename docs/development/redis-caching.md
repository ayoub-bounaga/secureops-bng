# Redis Caching Infrastructure

## 1. Purpose

Redis provides short-term caching and lightweight coordination for SecureOps services.

Redis is an optional infrastructure component and must never be treated as the source of truth for business data.

PostgreSQL remains the authoritative data store.

This document describes the Redis infrastructure configured for task T-011.

## 2. Infrastructure Configuration

Redis is configured in:

`infrastructure/docker/compose/compose.yaml`

| Setting | Value |
|---|---|
| Image | `redis:7.4.2-alpine` |
| Container name | `secureops-redis` |
| Redis port | `6379` |
| Host binding | `127.0.0.1` |
| Docker network | `secureops-network` |
| Maximum memory | `256mb` |
| Eviction policy | `allkeys-lru` |
| Authentication | Password required |
| RDB snapshots | Disabled |
| AOF persistence | Disabled |
| Persistent volume | None |

Redis credentials are provided through:

- `REDIS_PASSWORD`

The password is stored in the local `.env` file and must never be committed to Git.

The `.env.example` file contains a placeholder value for local configuration.

Redis is intended for temporary data. Disabling persistence is appropriate for the development cache configuration because PostgreSQL remains the source of truth.

## 3. Authentication and Network Security

Redis requires password authentication through the `requirepass` configuration.

The Redis host port is bound to `127.0.0.1:6379`, preventing direct exposure on external network interfaces.

Services running in the Docker network can reach Redis using:

- Host: `redis`
- Port: `6379`

Services running on the host (not in Docker) use `localhost:6379`.

The actual Redis password must be supplied through environment configuration.

Passwords, JWTs, refresh tokens, credentials, and other sensitive authentication material must not be stored in Redis cache.

## 4. Memory Management

Redis is limited to 256 MB of memory.

The configured eviction policy is:

`allkeys-lru`

When Redis reaches its memory limit, it can evict less recently used keys to make room for new entries.

Redis persistence is disabled:

- RDB snapshots: disabled (`save ""`)
- AOF: disabled (`appendonly no`)

This configuration is suitable for temporary cache data, not durable business records.

## 5. Key Naming Convention

All application cache keys must follow this convention:

`secureops:<service>:<organizationId>:<resource>:<id>`

Examples:

| Key | Purpose |
|---|---|
| `secureops:api-gateway:org-123:rate-limit:user-456` | API Gateway rate-limiting counter |
| `secureops:project:org-123:reference:project-789` | Project reference cache |
| `secureops:notification:org-123:lock:delivery-001` | Temporary coordination lock |

The `organizationId` component is mandatory for tenant-scoped data.

Services must ensure that cache keys are scoped to the correct organization to preserve tenant isolation.

Keys must not contain passwords, tokens, secrets, or other sensitive information.

## 6. TTL and Cache Policy

Every temporary Redis key must have an explicit expiration policy.

The initial application-level TTL policy is:

| Data category | TTL | Policy |
|---|---|---|
| Directory and reference cache | 5 minutes | Short-lived cache |
| Rate-limiting counters | Rate-limit window | Expire with the applicable rate-limit window |
| Temporary locks and coordination keys | 1 minute | Renew only when required |
| JWKS | Not stored in Redis | Handled by Spring Security/application-level JWKS caching |

TTL values are application-level policies. They are not automatically enforced by the Redis infrastructure configuration.

Services must explicitly set expiration when creating temporary keys.

Because `allkeys-lru` may evict any key, locks and counters must not be relied on for correctness-critical behavior.

## 7. Data Integrity and Source of Truth

PostgreSQL remains the authoritative source of business data.

Redis must never be the only location containing important business information.

The following data remains in PostgreSQL:

- Scan job records and lease information, including `scan_jobs.lease_until`.
- Idempotency and inbox records.
- Business entities and their authoritative state.
- Durable audit and security records.

Redis may hold temporary cache entries or lightweight coordination data, but losing Redis data must not result in loss of authoritative business information.

## 8. Tenant Isolation

SecureOps supports organization-level data isolation.

All tenant-scoped Redis keys must include the relevant `organizationId`.

Services must validate organization ownership and authorization before accessing cached data.

A cache hit must never bypass tenant authorization or access-control checks.

## 9. Health Check and Verification

The Redis health check is configured in Docker Compose using authenticated `redis-cli ping`.

The following local checks were performed.

### Container health

Command:

`docker compose --env-file .env -f infrastructure/docker/compose/compose.yaml ps redis`

Result:

`Up (healthy)`

### Authentication and connectivity

Command:

`docker compose --env-file .env -f infrastructure/docker/compose/compose.yaml exec redis sh -c "REDISCLI_AUTH=\"$REDIS_PASSWORD\" redis-cli ping"`

Result:

`PONG`

### Authentication enforcement

Command:

`docker compose --env-file .env -f infrastructure/docker/compose/compose.yaml exec redis redis-cli ping`

Result:

`(error) NOAUTH Authentication required.`

**Result:** Redis correctly rejects unauthenticated client requests.

### Memory and persistence configuration

The following settings were verified through Redis `CONFIG GET`:

| Setting | Verified value |
|---|---|
| `maxmemory` | `268435456` bytes (256 MB) |
| `maxmemory-policy` | `allkeys-lru` |
| `save` | Empty (disabled) |
| `appendonly` | `no` |

**Result:** Redis container health, password authentication, connectivity, memory limit, eviction policy, and disabled persistence were successfully verified locally.

## 10. Current Limitations

- Application-level Redis integrations have not yet been implemented.
- Cache key naming and TTL rules are architectural conventions for future service integrations.
- Rate-limiting and temporary coordination logic must be implemented by the relevant services.
- Production Redis high availability, TLS, and operational monitoring remain outside the current local development infrastructure scope.
- Redis must remain optional and must not replace PostgreSQL for durable business data.
- In the current development configuration, the Redis password is passed through the Docker Compose command configuration and may be visible through Docker inspection. Production deployments must use a protected configuration file or secret-management mechanism instead of exposing the password in container command arguments.

## 11. Task Reference

- Task: T-011 — Configure Redis
- Category: Infrastructure
- Priority: Medium
- Dependency: T-008 — Docker Compose

The Redis development infrastructure, authentication, health check, memory policy, and local connectivity verification have been completed. Application-level cache integration and enforcement of TTL and tenant-isolation conventions remain future implementation work.