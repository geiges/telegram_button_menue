"""
Storage for per-user menu state.

The package stores user selections (values, language) through a small
optional protocol. The default implementation uses python-telegram-bot's
context.user_data, which PTB keys by user id, so data stays per-user even
in group chats. Persistence across restarts comes from PTB's persistence
backends (e.g. PicklePersistence) and needs no code here.

Users with an existing database implement the UserDataStore protocol
(structural typing, no inheritance from this package) and pass it to
MenuRegistry or BotIntegrator.
"""

from typing import Any, Callable, Dict, Optional, Protocol, runtime_checkable

from telegram import Update
from telegram.ext import ContextTypes

# Callable that resolves the user's language (optional customization point)
LanguageGetter = Callable[[Update, ContextTypes.DEFAULT_TYPE], str]


@runtime_checkable
class UserDataStore(Protocol):
    """
    Storage for per-user menu state.

    Implement this protocol to integrate an existing database. Because it
    is a Protocol, implementations do not need to inherit from this
    package.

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
        """
        Return the value stored for this user under key.

        Args:
            update: Incoming Telegram update
            context: Handler context
            key: Data key to retrieve
            default: Value to return if key is not set

        Returns:
            The stored value, or default
        """
        ...

    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: Dict[str, Any],
    ) -> None:
        """
        Merge data for this user.

        Args:
            update: Incoming Telegram update
            context: Handler context
            data: Key/value pairs to merge into the user's data
        """
        ...


class ContextUserDataStore:
    """
    Default store backed by python-telegram-bot's context.user_data.

    Needs no configuration. PTB keys user_data by user id, so data stays
    per-user even in group chats. To persist it across restarts, add a
    persistence backend when building the application:

        application = (
            Application.builder()
            .token(token)
            .persistence(PicklePersistence(filepath="user_data.pickle"))
            .build()
        )

    Example:
        registry = MenuRegistry()  # uses ContextUserDataStore by default
    """

    async def get(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        key: str,
        default: Any = None,
    ) -> Any:
        """
        Return the value stored for this user under key.

        Args:
            update: Incoming Telegram update
            context: Handler context
            key: Data key to retrieve
            default: Value to return if key is not set

        Returns:
            The stored value, or default
        """
        return context.user_data.get(key, default)

    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: Dict[str, Any],
    ) -> None:
        """
        Merge data for this user.

        Args:
            update: Incoming Telegram update
            context: Handler context
            data: Key/value pairs to merge into context.user_data
        """
        context.user_data.update(data)
