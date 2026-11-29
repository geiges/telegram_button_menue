"""Shared fixtures: a small menu dict and fake Telegram objects."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from telegram import Chat, Message, PhotoSize

from telegram_menu import MenuCallback, MenuRegistry
from telegram_menu.models import button_key

TRANSLATIONS = {
    "heading_main": {"EN": "Main menu", "DE": "Hauptmenü"},
    "heading_language": {"EN": "Language", "DE": "Sprache"},
    "button_language": {"EN": "Language", "DE": "Sprache"},
    "button_back": {"EN": "Back", "DE": "Zurück"},
}


def make_menus():
    return {
        "main": {
            "title_key": "heading_main",
            "layout": [
                [{"translation_key": "button_language", "target_menu": "language"}],
                [{"text": "Alerts", "action": "toggle", "parameter": "alerts"}],
                [{"text": "Close", "target_menu": "_close"}],
            ],
        },
        "language": {
            "title_key": "heading_language",
            "parameter": "language",
            "show_settings": True,
            "parent_menu": "main",
            "layout": [
                [
                    {"text": "Deutsch", "action": "select", "value": "de"},
                    {"text": "English", "action": "select", "value": "en"},
                ],
                [{"translation_key": "button_back", "target_menu": "_back"}],
            ],
        },
    }


@pytest.fixture
def registry():
    return MenuRegistry(make_menus(), translations=TRANSLATIONS)


def make_message(photo=False):
    return Message(
        message_id=1,
        date=datetime.now(timezone.utc),
        chat=Chat(1, Chat.PRIVATE),
        photo=(PhotoSize("id", "uid", 10, 10),) if photo else None,
    )


def make_update(data=None, language_code="de", photo=False, message=True, user_id=7):
    query = None
    if data is not None:
        query = SimpleNamespace(
            data=data,
            message=make_message(photo) if message else None,
            answer=AsyncMock(),
            edit_message_text=AsyncMock(),
            edit_message_media=AsyncMock(),
            edit_message_reply_markup=AsyncMock(),
            delete_message=AsyncMock(),
        )
    return SimpleNamespace(
        callback_query=query,
        effective_user=SimpleNamespace(id=user_id, language_code=language_code),
        effective_chat=SimpleNamespace(id=1),
    )


@pytest.fixture
def context():
    return SimpleNamespace(
        user_data={},
        bot=SimpleNamespace(send_message=AsyncMock(), send_photo=AsyncMock()),
        drop_callback_data=MagicMock(),
    )


def press(registry, menu_id, row, col, owner=7, **kwargs):
    """An update for pressing layout[row][col] of menu_id, rendered for owner."""
    button = registry.menus[menu_id].layout[row][col]
    data = MenuCallback(menu_id, row, col, button_key(button), owner)
    return make_update(data, **kwargs)
