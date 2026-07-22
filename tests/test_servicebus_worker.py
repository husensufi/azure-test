import asyncio
import json

import servicebus_worker as servicebus_worker_module


class FakeWriter:
    async def run(self, prompt):
        assert prompt == "hello"
        return "draft"


class FakeReviewer:
    async def run(self, draft):
        assert draft == "draft"
        return "reviewed"


class FakeReceiver:
    def __init__(self):
        self.completed = []
        self.abandoned = []

    async def complete_message(self, message):
        self.completed.append(message)

    async def abandon_message(self, message):
        self.abandoned.append(message)


class FakeMessage:
    def __init__(self):
        self.body = json.dumps({"message": "hello"})
        self.message_id = "msg-1"


def test_process_message_completes_only_after_agents_succeed():
    receiver = FakeReceiver()
    message = FakeMessage()
    worker = servicebus_worker_module.ServiceBusWorker(
        connection_string="Endpoint=sb://example.servicebus.windows.net/;SharedAccessKeyName=test;SharedAccessKey=test",
        queue_name="queue",
        writer_agent=FakeWriter(),
        reviewer_agent=FakeReviewer(),
    )

    asyncio.run(worker._process_message(receiver, message))

    assert len(receiver.completed) == 1
    assert receiver.completed[0] is message
    assert receiver.abandoned == []
