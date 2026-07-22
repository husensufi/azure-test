"""Standalone Azure Service Bus worker that listens for queue messages and logs them."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
import sys
from pathlib import Path
from typing import Any

from azure.core.exceptions import AzureError
from azure.servicebus import ServiceBusClient, ServiceBusReceiveMode

from agents.reviewer_agent import ReviewerAgent
from agents.writer_agent import WriterAgent
from config.prompt_loader import PromptLoader
from config.settings import AppSettings
from utils.helpers import extract_agent_text


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("servicebus_worker")


class ServiceBusWorker:
    """Continuously receive messages from an Azure Service Bus queue and log them."""

    def __init__(
        self,
        connection_string: str,
        queue_name: str,
        max_retries: int = 3,
        shutdown_event: asyncio.Event | None = None,
        writer_agent: WriterAgent | None = None,
        reviewer_agent: ReviewerAgent | None = None,
        settings: AppSettings | None = None,
    ) -> None:
        self.connection_string = connection_string
        self.queue_name = queue_name
        self.max_retries = max_retries
        self.shutdown_event = shutdown_event or asyncio.Event()
        self._running = True
        self.writer_agent = writer_agent
        self.reviewer_agent = reviewer_agent
        self.settings = settings

    async def run(self) -> None:
        """Start listening for messages until interrupted or shutdown is requested."""
        if not self.connection_string:
            raise ValueError("SERVICE_BUS_CONNECTION_STRING is not configured.")
        if not self.queue_name:
            raise ValueError("SERVICE_BUS_QUEUE_NAME is not configured.")

        logger.info("Starting Service Bus worker for queue '%s'", self.queue_name)

        if self.writer_agent is None or self.reviewer_agent is None:
            await self._initialize_agents()

        try:
            client = ServiceBusClient.from_connection_string(self.connection_string)
            receiver = client.get_queue_receiver(
                queue_name=self.queue_name,
                receive_mode=ServiceBusReceiveMode.PEEK_LOCK,
            )

            with receiver:
                while self._running and not self.shutdown_event.is_set():
                    try:
                        received_messages = receiver.receive_messages(
                            max_message_count=1,
                            max_wait_time=5,
                        )
                        if not received_messages:
                            continue

                        for message in received_messages:
                            await self._process_message(receiver, message)
                    except AzureError as exc:
                        logger.exception("Azure Service Bus receive error: %s", exc)
                        await asyncio.sleep(5)

            client.close()
        except KeyboardInterrupt:
            logger.info("Worker stopped by user.")
        except AzureError as exc:
            logger.exception("Azure Service Bus error: %s", exc)
            raise
        finally:
            logger.info("Service Bus worker stopped.")

    async def _process_message(self, receiver: Any, message: Any) -> None:
        """Process a single Service Bus message with retries and message settlement."""
        body_text = self._decode_body(message.body)
        logger.info(
            "Received message from queue '%s' with message_id '%s': %s",
            self.queue_name,
            getattr(message, "message_id", "unknown"),
            body_text,
        )

        if self.writer_agent is None or self.reviewer_agent is None:
            await self._initialize_agents()

        for attempt in range(1, self.max_retries + 1):
            try:
                parsed = json.loads(body_text)
                logger.info("Parsed payload on attempt %s: %s", attempt, parsed)

                prompt_text = parsed.get("message", body_text)
                writer_result = await self.writer_agent.run(prompt_text)
                writer_output = extract_agent_text(writer_result)
                logger.info("Writer agent completed for message '%s'", getattr(message, "message_id", "unknown"))

                reviewer_result = await self.reviewer_agent.run(writer_output)
                reviewed_output = extract_agent_text(reviewer_result)
                logger.info("Reviewer agent completed for message '%s'", getattr(message, "message_id", "unknown"))
                logger.info("Processed output: %s", reviewed_output)

                await receiver.complete_message(message)
                logger.info("Completed message '%s'", getattr(message, "message_id", "unknown"))
                return
            except json.JSONDecodeError as exc:
                logger.warning(
                    "Message body is not valid JSON for message '%s' (attempt %s/%s): %s",
                    getattr(message, "message_id", "unknown"),
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(2)
                    continue
                logger.error(
                    "Giving up on message '%s' after %s attempts",
                    getattr(message, "message_id", "unknown"),
                    self.max_retries,
                )
                break
            except Exception as exc:  # pragma: no cover - defensive path
                logger.exception(
                    "Unexpected processing error for message '%s' (attempt %s/%s): %s",
                    getattr(message, "message_id", "unknown"),
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(2)
                    continue
                break

        logger.warning(
            "Abandoning message '%s' after processing failure",
            getattr(message, "message_id", "unknown"),
        )
        await receiver.abandon_message(message)

    async def _initialize_agents(self) -> None:
        """Initialize Writer and Reviewer agents from the existing project configuration."""
        if self.settings is None:
            self.settings = AppSettings.load()

        prompt_loader = PromptLoader(Path(self.settings.root_dir) / "prompts")
        writer_prompt = prompt_loader.load_system_prompt("writer.yaml")
        reviewer_prompt = prompt_loader.load_system_prompt("reviewer.yaml")

        self.writer_agent = WriterAgent(
            azure_settings=self.settings.azure_openai,
            system_prompt=writer_prompt,
        )
        self.reviewer_agent = ReviewerAgent(
            azure_settings=self.settings.azure_openai,
            system_prompt=reviewer_prompt,
        )

        logger.info("Initialized writer and reviewer agents for Service Bus worker")

    @staticmethod
    def _decode_body(body: Any) -> str:
        """Decode message body from bytes or string."""
        if isinstance(body, (bytes, bytearray)):
            return body.decode("utf-8")
        return str(body)

    def stop(self) -> None:
        """Request the worker to stop gracefully."""
        self._running = False
        self.shutdown_event.set()


async def main() -> None:
    connection_string = os.getenv("SERVICE_BUS_CONNECTION_STRING", "").strip().strip('"').strip("'")
    queue_name = os.getenv("SERVICE_BUS_QUEUE_NAME", "invoice-processing-queue").strip().strip('"').strip("'") or "invoice-processing-queue"

    worker = ServiceBusWorker(connection_string=connection_string, queue_name=queue_name)

    def _handle_signal(signum: int, _frame: Any) -> None:
        logger.info("Received shutdown signal %s", signum)
        worker.stop()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, lambda s=sig: _handle_signal(s, None))
        except NotImplementedError:
            pass

    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())

