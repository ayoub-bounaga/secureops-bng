# RabbitMQ Messaging Infrastructure

## 1. Purpose

RabbitMQ provides asynchronous messaging between SecureOps services, reducing direct service-to-service coupling.

The initial messaging flow supports scan requests:

- Scan Orchestrator publishes a `ScanRequested` event.
- The `Finding Service` consumes messages from the scan-requested queue.
- Failed messages are retried before being moved to the Dead Letter Queue (DLQ).

This document describes the infrastructure configured for task T-010.

## 2. Infrastructure Configuration

RabbitMQ is configured in:

`infrastructure/docker/compose/compose.yaml`

| Setting | Value |
|---|---|
| Image | `rabbitmq:4-management` |
| RabbitMQ version verified | `4.4.2` |
| AMQP port | `5672` |
| Management UI port | `15672` |
| AMQP host binding | `127.0.0.1` |
| Management host binding | `127.0.0.1` |
| Persistent volume | `secureops-rabbitmq-data` |
| Docker network | `secureops-network` |

The Management UI is available locally at:

`http://localhost:15672`

RabbitMQ credentials are provided through environment variables:

- `RABBITMQ_USER`
- `RABBITMQ_PASSWORD`

These variables are stored in the local `.env` file, which must not be committed to Git.

The `.env.example` file contains placeholder values for local configuration.

## 3. Exchanges

Three durable exchanges are configured in the default virtual host (`/`).

| Exchange | Type | Purpose |
|---|---|---|
| `secureops.events` | topic | Main application events |
| `secureops.retry` | direct | Routes messages to the retry queue |
| `secureops.dlx` | direct | Routes failed messages to the DLQ |

All three exchanges are durable and are configured with auto-delete disabled.

## 4. Queues and Bindings

All configured queues use the Classic queue type and are durable.

| Queue | Exchange | Routing key | Purpose |
|---|---|---|---|
| `finding.scan-requested` | `secureops.events` | `scan.requested` | Main scan-request queue |
| `finding.scan-requested.retry` | `secureops.retry` | `scan.requested.retry` | Delayed retry queue |
| `finding.scan-requested.dlq` | `secureops.dlx` | `scan.requested.failed` | Dead Letter Queue |

### Main queue

The `finding.scan-requested` queue receives scan-requested events through the `secureops.events` exchange.

A RabbitMQ policy named `secureops-main-retry` is attached to this queue.

Policy configuration:

- Pattern: `^finding\.scan-requested$`
- Priority: `10`
- Applied to: queues
- Dead-letter exchange: `secureops.retry`
- Dead-letter routing key: `scan.requested.retry`

When a consumer rejects a message without requeueing it, RabbitMQ routes the message to the retry exchange.

### Retry queue

The `finding.scan-requested.retry` queue has the following arguments:

| Argument | Value |
|---|---|
| `x-message-ttl` | `10000` milliseconds |
| `x-dead-letter-exchange` | `secureops.events` |
| `x-dead-letter-routing-key` | `scan.requested` |

After 10 seconds, an expired retry message is dead-lettered back to the main exchange and routed to the main queue.

### Dead Letter Queue

The `finding.scan-requested.dlq` queue receives messages published through `secureops.dlx` with routing key `scan.requested.failed`.

Messages remain in the DLQ for inspection and later handling.

## 5. Retry Strategy

The project retry limit is three total processing attempts.

| Attempt | Failure handling |
|---|---|
| 1 | Reject without requeue; route to Retry |
| 2 | Reject without requeue; route to Retry |
| 3 | Publish to DLQ, then acknowledge the original message |

The first two failures use the main queue's dead-letter policy and the retry queue's 10-second TTL.

**Important:** RabbitMQ's configured policy does not independently enforce the maximum of three attempts. The consuming application must inspect the message's dead-letter history (`x-death`) and enforce the retry limit.

After the third failed attempt, the consumer must publish the message to `secureops.dlx` using `scan.requested.failed`, confirm successful publication, and only then acknowledge the original message.

This avoids acknowledging the original message before the DLQ publication is confirmed.

## 6. Message Durability and Credentials

Messages are published as persistent messages using delivery mode `2`.

The exchanges and queues are durable so that their definitions survive broker restarts.

RabbitMQ credentials are injected through Docker Compose environment variables. Actual passwords must never be hardcoded in source files, scripts, documentation, or committed configuration.

The RabbitMQ data volume must be preserved during normal development and testing.

## 7. Verification and Test Results

A local integration test was executed using:

`scripts/rabbitmq_retry_test.py`

The test uses Python and Pika to simulate message processing against the configured RabbitMQ infrastructure.

The test message contains intentionally invalid JSON and has a unique `message_id`.

### Verified flow

1. Publish a persistent test message to `secureops.events`.
2. Consume and reject the message from the main queue.
3. Verify that RabbitMQ routes it through the retry queue.
4. Wait for the 10-second TTL and receive it again from the main queue.
5. Repeat the failure handling for the second attempt.
6. On the third attempt, publish the message to the DLQ.
7. Confirm the exact test message exists in the DLQ without deleting older messages.

### Successful test result

| Queue | Final message count |
|---|---:|
| `finding.scan-requested` | 0 |
| `finding.scan-requested.retry` | 0 |
| `finding.scan-requested.dlq` | 3 |

The DLQ contained two earlier test messages and the latest test message.

The test verified the exact test message using its unique `message_id`.

**Result:** The three-attempt retry flow and DLQ routing were successfully verified locally.

## 8. Current Limitations

- Business service consumers have not yet been implemented.
- The Python test script simulates consumer behavior; it is not a production consumer.
- The three-attempt limit is enforced by consumer logic, not by a RabbitMQ maximum-retry policy.
- Production integration and end-to-end event processing remain future implementation work.

## 9. Task Reference

- Task: T-010 — Configure RabbitMQ
- Category: Infrastructure
- Priority: High
- Dependency: T-008 — Docker Compose

The RabbitMQ broker, exchanges, queues, bindings, retry configuration, DLQ routing, and local verification have been completed for the infrastructure scope of T-010.