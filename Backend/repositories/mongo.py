"""MongoDB-backed chat history provider using motor."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection

from models.chat import ChatMessage, ChatRole

CHAT_MESSAGES_COLLECTION = "chat_messages"


class MongoChatHistoryRepository:
    """Persistent per-session chat history with a 10-turn sliding window."""

    def __init__(
        self,
        client: AsyncIOMotorClient,
        *,
        db_name: str,
        max_turns: int = 10,
        collection_name: str = CHAT_MESSAGES_COLLECTION,
    ) -> None:
        self._client = client
        self._collection: AsyncIOMotorCollection = client[db_name][collection_name]
        self._max_messages = max_turns * 2

    async def get_messages(self, session_id: str) -> list[ChatMessage]:
        cursor = (
            self._collection.find({"session_id": session_id})
            .sort("timestamp", 1)
            .limit(self._max_messages)
        )
        documents = await cursor.to_list(length=self._max_messages)
        return [
            ChatMessage(role=ChatRole(document["role"]), content=document["content"])
            for document in documents
        ]

    async def append_messages(self, session_id: str, messages: list[ChatMessage]) -> None:
        if not messages:
            return

        base_timestamp = datetime.now(UTC)
        documents = [
            {
                "session_id": session_id,
                "role": message.role.value,
                "content": message.content,
                "timestamp": base_timestamp + timedelta(microseconds=index),
            }
            for index, message in enumerate(messages)
        ]
        await self._collection.insert_many(documents)

        total = await self._collection.count_documents({"session_id": session_id})
        if total <= self._max_messages:
            return

        excess = total - self._max_messages
        oldest = await (
            self._collection.find({"session_id": session_id}, {"_id": 1})
            .sort("timestamp", 1)
            .limit(excess)
            .to_list(length=excess)
        )
        await self._collection.delete_many(
            {"_id": {"$in": [document["_id"] for document in oldest]}}
        )

    def close(self) -> None:
        self._client.close()
