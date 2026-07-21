"""Reusable Azure Service Bus publisher for queueing chat requests."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from azure.servicebus import ServiceBusClient, ServiceBusMessage
from azure.core.exceptions import AzureError


class ServiceBusPublisher:
    """Publish request payloads to an Azure Service Bus queue."""

    def __init__(self, connection_string: str, queue_name: str, logger: logging.Logger | None = None) -> None:
        """Initialize the publisher with Service Bus configuration."""
        self.connection_string = connection_string
        self.queue_name = queue_name
        self.logger = logger or logging.getLogger(__name__)

    async def publish_message(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Serialize a payload and publish it to the configured queue."""
        if not self.connection_string:
            raise ValueError("Service Bus connection string is not configured.")
        if not self.queue_name:
            raise ValueError("Service Bus queue name is not configured.")

        message_payload = {
            "caseId": str(uuid4()),
            "sessionId": str(uuid4()),
            "message": payload.get("message", ""),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        serialized_body = json.dumps(message_payload)
        self.logger.info(
            "Publishing message to Service Bus queue '%s' with caseId '%s'",
            self.queue_name,
            message_payload["caseId"],
        )

        try:
            async with ServiceBusClient.from_connection_string(self.connection_string) as client:
                async with client.get_queue_sender(queue_name=self.queue_name) as sender:
                    service_bus_message = ServiceBusMessage(
                        body=serialized_body,
                        content_type="application/json",
                    )
                    await sender.send_messages(service_bus_message)
        except (AzureError, ValueError) as exc:
            self.logger.exception(
                "Failed to publish message to Service Bus queue '%s'",
                self.queue_name,
            )
            raise RuntimeError(
                f"Failed to publish message to Service Bus queue '{self.queue_name}'."
            ) from exc

        self.logger.info(
            "Message published successfully to Service Bus queue '%s'",
            self.queue_name,
        )
        return message_payload
