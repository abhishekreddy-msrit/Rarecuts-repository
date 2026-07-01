"""Shared pytest hooks — isolate tests from live MongoDB connections."""

from unittest.mock import MagicMock, patch

# Patch motor before dependencies/main import a real AsyncIOMotorClient.
_motor_client_patcher = patch(
    "motor.motor_asyncio.AsyncIOMotorClient",
    return_value=MagicMock(),
)
_motor_client_patcher.start()
