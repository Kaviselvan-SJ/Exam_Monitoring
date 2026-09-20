import threading
import time
import pytest
from core.event_bus import EventBus
from models.event import TelemetryEvent, EventType


def test_event_bus_basic_publish_get():
    bus = EventBus(maxsize=100)
    event = TelemetryEvent(
        student_id="STU-1",
        session_id="SES-1",
        event_type=EventType.PROCESS_START,
        source="test",
        data={"process_name": "cmd.exe", "pid": 100},
    )

    published = bus.publish(event)
    assert published is True
    assert bus.qsize() == 1

    fetched = bus.get_event(block=False)
    assert fetched is not None
    assert fetched.event_id == event.event_id
    bus.task_done()
    assert bus.empty() is True


def test_event_bus_queue_capacity_and_overflow():
    bus = EventBus(maxsize=2)
    ev1 = TelemetryEvent(student_id="S", session_id="S", event_type=EventType.FILE_CREATE, source="f", data={})
    ev2 = TelemetryEvent(student_id="S", session_id="S", event_type=EventType.FILE_CREATE, source="f", data={})
    ev3 = TelemetryEvent(student_id="S", session_id="S", event_type=EventType.FILE_CREATE, source="f", data={})

    assert bus.publish(ev1) is True
    assert bus.publish(ev2) is True
    # Third event should drop cleanly without raising an exception
    assert bus.publish(ev3) is False
    assert bus.dropped_count() == 1


def test_event_bus_thread_safety():
    bus = EventBus(maxsize=1000)
    num_threads = 5
    events_per_thread = 50

    def producer(thread_id: int):
        for i in range(events_per_thread):
            ev = TelemetryEvent(
                student_id="STU",
                session_id="SES",
                event_type=EventType.WINDOW_ACTIVE,
                source=f"thread_{thread_id}",
                data={"index": i},
            )
            bus.publish(ev)

    threads = [threading.Thread(target=producer, args=(t,)) for t in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert bus.qsize() == num_threads * events_per_thread


def test_event_bus_stop_sentinel():
    bus = EventBus()
    bus.stop()
    sentinel = bus.get_event(block=False)
    assert sentinel is None or sentinel is None
