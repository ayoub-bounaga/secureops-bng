# RabbitMQ Messaging Infrastructure

## 1. Purpose

RabbitMQ provides asynchronous messaging between SecureOps services, reducing direct service-to-service coupling.

The initial messaging flow supports the `ScanRequested` event:

- Scan Orchestrator publishes a `ScanRequested` event.
- Agent Gateway consumes the event for agent-side scan dispatch coordination.
- Audit consumes the original event for audit-related processing.
- Failed Agent Gateway messages are retried before being moved to the Dead Letter Queue (DLQ).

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

All three exchanges are durable and have auto-delete disabled.

## 4. Queues and Bindings

All configured queues use the Classic queue type and are durable.

| Queue | Exchange | Routing key | Purpose |
|---|---|---|---|
| `agent-gateway.scan-requested` | `secureops.events` | `scan.requested` | Main Agent Gateway event queue |
| `agent-gateway.scan-requested` | `secureops.events` | `agent-gateway.scan-requested` | Dedicated retry return binding |
| `agent-gateway.scan-requested.retry` | `secureops.retry` | `agent-gateway.scan-requested.retry` | Delayed retry queue |
| `agent-gateway.scan-requested.dlq` | `secureops.dlx` | `agent-gateway.scan-requested.failed` | Dead Letter Queue |
| `audit.scan-requested` | `secureops.events` | `scan.requested` | Audit event queue |

### Main queue and Audit routing

The original `ScanRequested` event is published to `secureops.events` using routing key `scan.requested`.

It is delivered to both:

- `agent-gateway.scan-requested`
- `audit.scan-requested`

The dedicated routing key `agent-gateway.scan-requested` is bound only to the Agent Gateway queue. It is used when retry messages return from the retry queue, preventing retry deliveries from being duplicated to Audit.

### Main queue retry policy

A RabbitMQ policy named `secureops-agent-gateway-retry` is attached to the main Agent Gateway queue.

Policy configuration:

- Pattern: `^agent-gateway\.scan-requested$`
- Priority: `10`
- Applied to: queues
- Dead-letter exchange: `secureops.retry`
- Dead-letter routing key: `agent-gateway.scan-requested.retry`

When a consumer rejects a message without requeueing it, RabbitMQ routes the message to the retry exchange.

### Retry queue

The `agent-gateway.scan-requested.retry` queue has the following arguments:

| Argument | Value |
|---|---|
| `x-message-ttl` | `10000` milliseconds |
| `x-dead-letter-exchange` | `secureops.events` |
| `x-dead-letter-routing-key` | `agent-gateway.scan-requested` |

After 10 seconds, an expired retry message is dead-lettered back to the main exchange and routed only to the Agent Gateway queue.

### Dead Letter Queue

The `agent-gateway.scan-requested.dlq` queue receives messages published through `secureops.dlx` with routing key `agent-gateway.scan-requested.failed`.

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

After the third failed attempt, the consumer must publish the message to `secureops.dlx` using routing key `agent-gateway.scan-requested.failed`, confirm successful publication, and only then acknowledge the original message.

This avoids acknowledging the original message before the DLQ publication is confirmed.

## 6. Message Durability and Credentials

Messages are published as persistent messages using delivery mode `2`.

The exchanges and queues are durable so that their definitions survive broker restarts.

RabbitMQ credentials are injected through Docker Compose environment variables. Actual passwords must never be hardcoded in source files, scripts, documentation, or committed configuration.

The RabbitMQ data volume must be preserved during normal development and testing.

## 7. Verification and Test Results

A local integration test was executed using:

`scripts/rabbitmq_retry_test.py`

The test uses Python and Pika to simulate message processing against the configured RabbitMQ infrastructure. It is not a production Java consumer.

The test message contains intentionally invalid JSON and has a unique `message_id`.

### Verified flow

1. Record the initial Main, Retry, DLQ, and Audit queue counts.
2. Publish a persistent test message directly to the Agent Gateway routing key.
3. Consume and reject the message from the main queue.
4. Verify that RabbitMQ routes it through the retry queue.
5. Wait for the 10-second TTL and receive it again from the main queue.
6. Repeat the failure handling for the second attempt.
7. On the third attempt, publish the message to the DLQ.
8. Confirm the exact test message exists in the DLQ without deleting older messages.
9. Verify that the Audit queue count remains unchanged.

### Latest successful test result

| Queue | Final message count |
|---|---:|
| `agent-gateway.scan-requested` | 0 |
| `agent-gateway.scan-requested.retry` | 0 |
| `agent-gateway.scan-requested.dlq` | 3 |
| `audit.scan-requested` | 1 |

The Agent Gateway DLQ contained two earlier test messages and the latest test message. The Audit queue retained its existing message.

The test verified the exact test message using its unique `message_id`.

**Result:** The three-attempt retry flow, DLQ routing, and Audit queue preservation were successfully verified locally.

### Historical test data

The previous `finding.scan-requested.dlq` queue was retained with three historical test messages during topology correction. It is not part of the active topology. These messages must be inspected or archived before any cleanup.

## 8. Current Limitations

- Business service consumers have not yet been implemented.
- The Python test script simulates consumer behavior; it is not a production consumer.
- The three-attempt limit is enforced by consumer logic, not by a RabbitMQ maximum-retry policy.
- Production integration and end-to-end event processing remain future implementation work.
- Publisher confirms and application-level transactional outbox integration must be implemented and verified by the relevant producers.

## 9. Task Reference

- Task: T-010 — Configure RabbitMQ
- Category: Infrastructure
- Priority: High
- Dependency: T-008 — Docker Compose

The RabbitMQ broker, exchanges, queues, bindings, retry configuration, DLQ routing, and local infrastructure verification have been completed for the infrastructure scope of T-010.