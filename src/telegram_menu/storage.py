"""Storage for per-user menu state.

The default store uses python-telegram-bot's context.user_data, which PTB
keys by user id, so data stays per-user even in group chats. Persistence
across restarts comes from PTB's persistence backends (e.g.
PicklePersistence) and needs no code here.

Users with an existing database implement the UserDataStore protocol
(structural typing, no inheritance from this package) and pass it to
MenuRegistry.
"""

from collections.abc import Awaitable, Callable
from typing import Any, Protocol, runtime_checkable

from telegram import Update
from telegram.ext import ContextTypes

from .exceptions import MenuError

LanguageGetter = Callable[[Update, ContextTypes.DEFAULT_TYPE], str | Awaitable[str]]
"""Optional hook that returns the user's language code (sync or async)."""


@runtime_checkable
class UserDataStore(Protocol):
    """Storage for per-user menu state.

    Implement this protocol to use your own database. The user id is
    available as ``update.effective_user.id``.

    Note:
        'language' is a reserved key: it holds the language the user
        selected through a menu.
    """

    async def get(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        key: str,
        default: Any = None,
    ) -> Any:
        """Return the value stored for this user under key, or default."""
        ...

    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: dict[str, Any],
    ) -> None:
        """Merge data into this user's stored values."""
        ...


class ContextUserDataStore:
    """Default store backed by context.user_data.

    To keep the data across restarts, add a persistence backend:

        application = (
            Application.builder()
            .token(token)
            .arbitrary_callback_data(True)
            .persistence(PicklePersistence(filepath="bot.pickle"))
            .build()
        )
    """

    async def get(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        key: str,
        default: Any = None,
    ) -> Any:
        """Return the value stored for this user under key, or default.

        Updates without a user (e.g. channel posts) have no user_data;
        default is returned for them.
        """
        if context.user_data is None:
            return default
        return context.user_data.get(key, default)

    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: dict[str, Any],
    ) -> None:
        """Merge data into context.user_data.

        Raises:
            MenuError: If the update has no user, so there is nowhere to save.
        """
        if context.user_data is None:
            raise MenuError("Cannot save menu data: this update has no user")
        context.user_data.update(data)
