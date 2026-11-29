"""Integration tests with a real PTB Application (no network)."""

import pickle

import pytest
from telegram import CallbackQuery, Update, User
from telegram.ext import Application, CallbackQueryHandler, CommandHandler

from telegram_menu import MenuCallback, MenuConfigError, MenuRegistry

from .conftest import make_menus, make_message

TOKEN = "123456:TEST"


def build_app(arbitrary_callback_data=True):
    builder = Application.builder().token(TOKEN)
    return builder.arbitrary_callback_data(arbitrary_callback_data).build()


def test_root_menu_must_exist():
    with pytest.raises(MenuConfigError, match="Root menu 'start'"):
        MenuRegistry(make_menus(), root_menu="start")


def test_register_requires_arbitrary_callback_data(registry):
    with pytest.raises(MenuConfigError, match="arbitrary_callback_data"):
        registry.register_with_bot(build_app(arbitrary_callback_data=False))


def test_register_adds_handlers(registry):
    app = build_app()
    registry.register_with_bot(app, group=3)
    handlers = app.handlers[3]
    assert isinstance(handlers[0], CommandHandler)
    assert handlers[0].commands == frozenset({"setup"})
    assert all(isinstance(h, CallbackQueryHandler) for h in handlers[1:])


async def test_button_round_trip_through_callback_data_cache(registry, context):
    """The keyboard survives PTB's cache and matches the menu handler."""
    app = build_app()
    registry.register_with_bot(app)
    _, markup = await registry.handlers.render(
        Update(1), context, registry.menus["main"]
    )
    expected = markup.inline_keyboard[1][0].callback_data
    sent = app.bot.callback_data_cache.process_keyboard(markup)
    raw_data = sent.inline_keyboard[1][0].callback_data
    assert isinstance(raw_data, str) and len(raw_data.encode()) <= 64

    query = CallbackQuery(
        "1", User(1, "u", False), "chat", data=raw_data, message=make_message()
    )
    app.bot.callback_data_cache.process_callback_query(query)
    assert query.data == expected
    update = Update(2, callback_query=query)
    menu_handler, expired_handler = app.handlers[0][1:]
    assert menu_handler.check_update(update)
    assert not expired_handler.check_update(update)


def test_menu_callback_is_picklable_for_persistence():
    data = MenuCallback("main", 1, 0, 42, None)
    assert pickle.loads(pickle.dumps(data)) == data
