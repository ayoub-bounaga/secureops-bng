
import json
import time
import uuid
from pathlib import Path

import pika


MAIN_QUEUE = "finding.scan-requested"
RETRY_QUEUE = "finding.scan-requested.retry"
DLQ = "finding.scan-requested.dlq"

MAIN_EXCHANGE = "secureops.events"
DLX_EXCHANGE = "secureops.dlx"

MAIN_ROUTING_KEY = "scan.requested"
DLQ_ROUTING_KEY = "scan.requested.failed"

MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 90


def load_env():
    env = {}

    for line in Path(".env").read_text(
        encoding="utf-8-sig"
    ).splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")

    return env


def queue_count(channel, queue):
    result = channel.queue_declare(
        queue=queue,
        passive=True
    )
    return result.method.message_count


def get_main_rejection_count(headers):
    deaths = (headers or {}).get("x-death", [])

    for death in deaths:
        queue = death.get("queue")
        reason = death.get("reason")

        if isinstance(queue, bytes):
            queue = queue.decode()

        if isinstance(reason, bytes):
            reason = reason.decode()

        if queue == MAIN_QUEUE and reason == "rejected":
            return int(death.get("count", 0))

    return 0


def find_message_in_queue(channel, queue, target_id):
    """
    Inspect messages without acknowledging or deleting them.

    Every delivery is requeued before returning.
    The target is identified by its unique message_id.
    """
    held_delivery_tags = []
    found = False

    try:
        while True:
            method, properties, body = channel.basic_get(
                queue=queue,
                auto_ack=False
            )

            if method is None:
                break

            held_delivery_tags.append(method.delivery_tag)

            if properties.message_id == target_id:
                found = True
                break

    finally:
        # Requeue all messages read during inspection.
        # No message is acknowledged or deleted.
        if held_delivery_tags:
            channel.basic_nack(
                delivery_tag=held_delivery_tags[-1],
                multiple=True,
                requeue=True
            )

    return found


def main():
    env = load_env()

    username = env.get("RABBITMQ_USER")
    password = env.get("RABBITMQ_PASSWORD")

    if not username or not password:
        raise RuntimeError(
            "RabbitMQ credentials missing from .env"
        )

    credentials = pika.PlainCredentials(username, password)

    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host="127.0.0.1",
            port=5672,
            credentials=credentials,
            heartbeat=30,
            blocked_connection_timeout=30
        )
    )

    channel = connection.channel()
    channel.confirm_delivery()

    test_id = str(uuid.uuid4())

    try:
        # Preserve existing messages in Main and Retry.
        initial_main = queue_count(channel, MAIN_QUEUE)
        initial_retry = queue_count(channel, RETRY_QUEUE)

        if initial_main != 0 or initial_retry != 0:
            raise RuntimeError(
                "Main or Retry queue is not empty: "
                f"Main={initial_main}, Retry={initial_retry}. "
                "Test stopped to preserve existing messages."
            )

        # Record existing DLQ messages.
        initial_dlq_count = queue_count(channel, DLQ)

        # Intentionally malformed JSON.
        body = b'{"scanId":"TEST-001","repository":'

        channel.basic_publish(
            exchange=MAIN_EXCHANGE,
            routing_key=MAIN_ROUTING_KEY,
            body=body,
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json",
                message_id=test_id,
                headers={
                    "x-secureops-test-id": test_id
                }
            ),
            mandatory=True
        )

        print(f"Published test message: {test_id}")

        deadline = time.monotonic() + TIMEOUT_SECONDS
        completed = False

        while time.monotonic() < deadline:
            method, properties, message = channel.basic_get(
                queue=MAIN_QUEUE,
                auto_ack=False
            )

            if method is None:
                time.sleep(1)
                continue

            if properties.message_id != test_id:
                channel.basic_nack(
                    delivery_tag=method.delivery_tag,
                    requeue=True
                )
                raise RuntimeError(
                    "Unexpected message received from Main. "
                    "Message was requeued; test stopped."
                )

            rejected_count = get_main_rejection_count(
                properties.headers
            )
            attempt = rejected_count + 1

            if attempt > MAX_ATTEMPTS:
                channel.basic_nack(
                    delivery_tag=method.delivery_tag,
                    requeue=True
                )
                raise RuntimeError(
                    "Attempt count exceeded configured maximum."
                )

            print(f"Attempt {attempt}/{MAX_ATTEMPTS}")

            try:
                json.loads(message)
                channel.basic_nack(
                    delivery_tag=method.delivery_tag,
                    requeue=True
                )
                raise RuntimeError(
                    "Expected invalid JSON, but message was valid."
                )

            except json.JSONDecodeError:
                print("Invalid JSON detected.")

            if attempt < MAX_ATTEMPTS:
                # Main queue policy should route the rejected
                # message to the Retry queue.
                channel.basic_nack(
                    delivery_tag=method.delivery_tag,
                    requeue=False
                )

                print(
                    "Rejected: RabbitMQ policy should route to Retry."
                )
                print(
                    "Waiting for TTL and return to Main..."
                )
                continue

            # Third failed attempt:
            # publish to DLQ and confirm before acknowledging Main.
            channel.basic_publish(
                exchange=DLX_EXCHANGE,
                routing_key=DLQ_ROUTING_KEY,
                body=message,
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/json",
                    message_id=test_id,
                    headers={
                        "x-secureops-test-id": test_id,
                        "x-final-attempt": attempt
                    }
                ),
                mandatory=True
            )

            channel.basic_ack(
                delivery_tag=method.delivery_tag
            )

            print(
                "Third attempt failed: message published to DLQ."
            )

            completed = True
            break

        if not completed:
            raise TimeoutError(
                "Timed out waiting for test message."
            )

        # Locate the exact test message among existing DLQ messages.
        found_in_dlq = find_message_in_queue(
            channel,
            DLQ,
            test_id
        )

        if not found_in_dlq:
            raise RuntimeError(
                "Test message was not found in DLQ."
            )

        print(
            "Verified: exact test message found in DLQ."
        )

        final_main = queue_count(channel, MAIN_QUEUE)
        final_retry = queue_count(channel, RETRY_QUEUE)
        final_dlq = queue_count(channel, DLQ)

        print("\nFinal queue counts:")
        print(f"Main:  {final_main}")
        print(f"Retry: {final_retry}")
        print(f"DLQ:   {final_dlq}")

        if (
            final_main == 0
            and final_retry == 0
            and final_dlq == initial_dlq_count + 1
        ):
            print(
                "\nSUCCESS: Test message reached DLQ "
                "after 3 attempts."
            )
        else:
            print(
                "\nCHECK REQUIRED: Unexpected queue counts."
            )

    finally:
        connection.close()


if __name__ == "__main__":
    main()
