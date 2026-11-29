"""Tests for ContextUserDataStore."""

from types import SimpleNamespace

import pytest

from telegram_menu import ContextUserDataStore, MenuError, UserDataStore


async def test_get_and_save():
    store = ContextUserDataStore()
    context = SimpleNamespace(user_data={})
    assert isinstance(store, UserDataStore)
    assert await store.get(None, context, "x", "default") == "default"
    await store.save(None, context, {"x": 1})
    assert await store.get(None, context, "x") == 1


async def test_update_without_user():
    store = ContextUserDataStore()
    context = SimpleNamespace(user_data=None)
    assert await store.get(None, context, "x", "default") == "default"
    with pytest.raises(MenuError, match="no user"):
        await store.save(None, context, {"x": 1})
