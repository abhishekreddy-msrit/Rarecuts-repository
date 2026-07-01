"""Shared pytest hooks — isolate tests from live MongoDB connections."""

from unittest.mock import MagicMock, patch

# Patch where dependencies binds the client — shields tests from real TCP connections.
_motor_client_patcher = patch(
    "dependencies.AsyncIOMotorClient",
    return_value=MagicMock(),
)
_motor_client_patcher.start()
