# Docker Compose

This directory contains the local Docker Compose configuration for SecureOps BNG.

## Configuration

- `compose.yaml`: Main Compose configuration.
- `.env`: Local environment variables stored at the repository root.
- `.env.example`: Safe environment variable template.
- PostgreSQL is exposed locally on `127.0.0.1:15432`.

## Usage

Run Compose commands from the repository root.

Validate the configuration:

```bash
docker compose --profile data --env-file .env -f infrastructure/docker/compose/compose.yaml config
```

Start services:

```bash
docker compose --profile data --env-file .env -f infrastructure/docker/compose/compose.yaml up -d
```

Check service status:

```bash
docker compose --profile data --env-file .env -f infrastructure/docker/compose/compose.yaml ps
```

Stop services:

```bash
docker compose --profile data --env-file .env -f infrastructure/docker/compose/compose.yaml down
```

## Security

- Never commit `.env` files or real credentials.
- Use `.env.example` as a template only.
- Use named volumes for persistent service data.
- Configure health checks for required services.
- Keep service-specific configuration in dedicated roadmap tasks.