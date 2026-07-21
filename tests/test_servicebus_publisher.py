import asyncio
import json

import utils.servicebus_publisher as servicebus_publisher


def test_publish_message_serializes_and_sends(monkeypatch):
    sent_messages = []

    class FakeSender:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def send_messages(self, message):
            sent_messages.append(message)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.sender = FakeSender()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        @classmethod
        def from_connection_string(cls, connection_string):
            return cls(connection_string=connection_string)

        def get_queue_sender(self, queue_name=None, **kwargs):
            return self.sender

    class FakeMessage:
        def __init__(self, body, content_type=None):
            self.body = body
            self.content_type = content_type

    monkeypatch.setattr(servicebus_publisher, "ServiceBusClient", FakeClient)
    monkeypatch.setattr(servicebus_publisher, "ServiceBusMessage", FakeMessage)

    publisher = servicebus_publisher.ServiceBusPublisher("endpoint", "queue")
    payload = {"message": "hello"}

    asyncio.run(publisher.publish_message(payload))

    assert len(sent_messages) == 1
    message = sent_messages[0]
    assert message.content_type == "application/json"
    body = json.loads(message.body)
    assert body["message"] == "hello"
    assert body["caseId"]
    assert body["timestamp"]
