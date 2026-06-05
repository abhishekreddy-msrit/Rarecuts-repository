"""Unit tests for the in-memory chat history repository."""

import asyncio
from collections.abc import Callable

import pytest

from models.chat import ChatMessage, ChatRole
from repositories.memory import InMemoryChatHistoryRepository

USER = ChatRole.USER
ASSISTANT = ChatRole.ASSISTANT


class FakeClock:
    """Deterministic monotonic clock for TTL and LRU eviction tests."""

    def __init__(self, start: float = 0.0) -> None:
        self._now = start

    def monotonic(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += seconds


def make_pair(index: int) -> list[ChatMessage]:
    return [
        ChatMessage(role=USER, content=f"user-{index}"),
        ChatMessage(role=ASSISTANT, content=f"assistant-{index}"),
    ]


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repository(clock: FakeClock) -> InMemoryChatHistoryRepository:
    return InMemoryChatHistoryRepository(clock=clock.monotonic)


@pytest.mark.asyncio
async def test_get_messages_returns_empty_list_for_unknown_session(
    repository: InMemoryChatHistoryRepository,
) -> None:
    messages = await repository.get_messages("unknown-session")

    assert messages == []


@pytest.mark.asyncio
async def test_append_messages_stores_user_and_assistant_pair(
    repository: InMemoryChatHistoryRepository,
) -> None:
    session_id = "session-alpha"
    turn = make_pair(1)

    await repository.append_messages(session_id, turn)
    messages = await repository.get_messages(session_id)

    assert messages == turn


@pytest.mark.asyncio
async def test_get_messages_returns_a_copy_not_internal_reference(
    repository: InMemoryChatHistoryRepository,
) -> None:
    session_id = "session-copy"
    turn = make_pair(1)

    await repository.append_messages(session_id, turn)
    messages = await repository.get_messages(session_id)
    messages.clear()

    assert await repository.get_messages(session_id) == turn


@pytest.mark.asyncio
async def test_sliding_window_retains_last_ten_pairs(
    repository: InMemoryChatHistoryRepository,
) -> None:
    session_id = "session-window"

    for index in range(1, 12):
        await repository.append_messages(session_id, make_pair(index))

    messages = await repository.get_messages(session_id)

    assert len(messages) == 20
    assert messages[0].content == "user-2"
    assert messages[-1].content == "assistant-11"


@pytest.mark.asyncio
async def test_session_expires_after_ttl(
    clock: FakeClock,
) -> None:
    repository = InMemoryChatHistoryRepository(
        session_ttl_seconds=3600,
        clock=clock.monotonic,
    )
    session_id = "session-ttl"

    await repository.append_messages(session_id, make_pair(1))
    clock.advance(3601)

    assert await repository.get_messages(session_id) == []


@pytest.mark.asyncio
async def test_expired_session_is_removed_on_access(
    clock: FakeClock,
) -> None:
    repository = InMemoryChatHistoryRepository(
        max_sessions=10_000,
        session_ttl_seconds=3600,
        clock=clock.monotonic,
    )
    session_id = "session-expired"

    await repository.append_messages(session_id, make_pair(1))
    clock.advance(3601)
    await repository.get_messages(session_id)

    assert repository.session_count == 0


@pytest.mark.asyncio
async def test_active_session_refreshes_ttl(
    clock: FakeClock,
) -> None:
    repository = InMemoryChatHistoryRepository(
        session_ttl_seconds=3600,
        clock=clock.monotonic,
    )
    session_id = "session-refresh"

    await repository.append_messages(session_id, make_pair(1))
    clock.advance(1800)
    await repository.get_messages(session_id)
    clock.advance(1800)

    messages = await repository.get_messages(session_id)

    assert messages == make_pair(1)


@pytest.mark.asyncio
async def test_max_sessions_evicts_least_recently_used_session(
    clock: FakeClock,
) -> None:
    repository = InMemoryChatHistoryRepository(
        max_sessions=2,
        session_ttl_seconds=3600,
        clock=clock.monotonic,
    )

    await repository.append_messages("session-a", make_pair(1))
    clock.advance(1)
    await repository.append_messages("session-b", make_pair(2))
    clock.advance(1)
    await repository.append_messages("session-c", make_pair(3))

    assert await repository.get_messages("session-a") == []
    assert await repository.get_messages("session-b") == make_pair(2)
    assert await repository.get_messages("session-c") == make_pair(3)


@pytest.mark.asyncio
async def test_concurrent_appends_to_same_session_remain_consistent() -> None:
    repository = InMemoryChatHistoryRepository()
    session_id = "session-concurrent"

    await asyncio.gather(
        repository.append_messages(session_id, make_pair(1)),
        repository.append_messages(session_id, make_pair(2)),
    )

    messages = await repository.get_messages(session_id)

    assert len(messages) == 4
    assert [message.content for message in messages] == [
        "user-1",
        "assistant-1",
        "user-2",
        "assistant-2",
    ]


@pytest.mark.asyncio
async def test_repository_default_configuration(
    repository: InMemoryChatHistoryRepository,
) -> None:
    clock_provider: Callable[[], float] = FakeClock().monotonic

    configured = InMemoryChatHistoryRepository(
        max_turns=10,
        max_sessions=10_000,
        session_ttl_seconds=3600,
        clock=clock_provider,
    )

    assert configured.max_turns == 10
    assert configured.max_sessions == 10_000
    assert configured.session_ttl_seconds == 3600
