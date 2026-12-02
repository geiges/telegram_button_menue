"""Tests for rendering menus and handling button presses."""

from unittest.mock import AsyncMock

import pytest
from telegram.error import BadRequest

from telegram_menu import MenuCallback, MenuRegistry, SaveFunctionError

from .conftest import TRANSLATIONS, make_menus, make_update, press


def keyboard_texts(markup):
    return [[b.text for b in row] for row in markup.inline_keyboard]


async def test_render_translates_and_attaches_callbacks(registry, context):
    text, markup = await registry.handlers.render(
        make_update(), context, registry.menus["main"]
    )
    assert text == "Hauptmenü"
    assert keyboard_texts(markup) == [["Sprache"], ["Alerts"], ["Close"]]
    data = markup.inline_keyboard[1][0].callback_data
    assert (data.menu_id, data.row, data.col, data.user_id) == ("main", 1, 0, 7)


async def test_render_shows_settings_escaped(registry, context):
    context.user_data["language"] = "<de>"
    text, _ = await registry.handlers.render(
        make_update(), context, registry.menus["language"]
    )
    assert text.endswith("(selected: <b>&lt;de&gt;</b>)")


async def test_send_menu_sends_root(registry, context):
    await registry.handlers.send_menu(make_update(), context)
    args = context.bot.send_message.await_args
    assert args.args[:2] == (1, "Hauptmenü")


async def test_send_menu_without_chat_does_nothing(registry, context):
    update = make_update()
    update.effective_chat = None
    await registry.handlers.send_menu(update, context)
    context.bot.send_message.assert_not_awaited()


async def test_navigate(registry, context):
    update = press(registry, "main", 0, 0)
    await registry.handlers.on_callback(update, context)
    update.callback_query.answer.assert_awaited_once()
    text = update.callback_query.edit_message_text.await_args.args[0]
    assert text == "Sprache"


async def test_select_saves_and_redisplays(registry, context):
    update = press(registry, "language", 0, 1)
    await registry.handlers.on_callback(update, context)
    assert context.user_data == {"language": "en"}
    # The language just changed, so the menu is shown in English.
    text = update.callback_query.edit_message_text.await_args.args[0]
    assert text == "Language\n(selected: <b>en</b>)"


async def test_toggle(registry, context):
    for expected in ("yes", "no", "yes"):
        await registry.handlers.on_callback(press(registry, "main", 1, 0), context)
        assert context.user_data["alerts"] == expected


async def test_toggle_bool(registry, context):
    context.user_data["alerts"] = True
    await registry.handlers.on_callback(press(registry, "main", 1, 0), context)
    assert context.user_data["alerts"] is False


@pytest.mark.parametrize(
    ("menu_id", "row", "col", "expected_title"),
    [("language", 1, 0, "Hauptmenü")],
)
async def test_back(registry, context, menu_id, row, col, expected_title):
    update = press(registry, menu_id, row, col)
    await registry.handlers.on_callback(update, context)
    assert update.callback_query.edit_message_text.await_args.args[0] == expected_title


async def test_back_and_root_without_parent_go_to_root(context):
    menus = make_menus()
    menus["language"].pop("parent_menu")
    menus["language"]["layout"].append([{"text": "Top", "target_menu": "_root"}])
    registry = MenuRegistry(menus, translations=TRANSLATIONS)
    for row in (1, 2):
        update = press(registry, "language", row, 0)
        await registry.handlers.on_callback(update, context)
        assert update.callback_query.edit_message_text.await_args.args[0] == (
            "Hauptmenü"
        )


async def test_close_deletes_message(registry, context):
    update = press(registry, "main", 2, 0)
    await registry.handlers.on_callback(update, context)
    update.callback_query.delete_message.assert_awaited_once()


async def test_close_old_message_removes_keyboard(registry, context):
    update = press(registry, "main", 2, 0)
    update.callback_query.delete_message.side_effect = BadRequest("too old")
    await registry.handlers.on_callback(update, context)
    update.callback_query.edit_message_reply_markup.assert_awaited_once_with(None)


@pytest.mark.parametrize(
    "data",
    [
        MenuCallback("gone", 0, 0, 0, 7),
        MenuCallback("main", 9, 0, 0, 7),
        MenuCallback("main", 1, 0, 12345, 7),  # another button moved here
    ],
)
async def test_unknown_or_changed_button_shows_root(registry, context, data):
    update = make_update(data)
    await registry.handlers.on_callback(update, context)
    assert update.callback_query.edit_message_text.await_args.args[0] == "Hauptmenü"
    assert context.user_data == {}


async def test_foreign_callback_data_is_ignored(registry, context):
    update = make_update("some_string")
    await registry.handlers.on_callback(update, context)
    update.callback_query.answer.assert_not_awaited()


async def test_on_expired(registry, context):
    update = make_update(object())
    await registry.handlers.on_expired(update, context)
    update.callback_query.answer.assert_awaited_once()
    assert update.callback_query.edit_message_text.await_args.args[0] == "Hauptmenü"
    await registry.handlers.on_expired(make_update(), context)  # no query: no-op


async def test_visibility_sync_and_async(context):
    async def is_admin(update, context, store):
        return await store.get(update, context, "admin", False)

    menus = make_menus()
    menus["main"]["layout"].append(
        [{"text": "Admin", "target_menu": "language", "visible": is_admin}]
    )
    menus["main"]["layout"].append(
        [{"text": "Never", "target_menu": "language", "visible": lambda *a: False}]
    )
    registry = MenuRegistry(menus)
    main = registry.menus["main"]

    _, markup = await registry.handlers.render(make_update(), context, main)
    assert ["Admin"] not in keyboard_texts(markup)
    # A hidden button cannot be pressed, even with an old keyboard.
    update = press(registry, "main", 3, 0)
    await registry.handlers.on_callback(update, context)
    assert update.callback_query.edit_message_text.await_args.args[0] == (
        "heading_main"  # no translations given: the key is shown
    )

    context.user_data["admin"] = True
    _, markup = await registry.handlers.render(make_update(), context, main)
    assert ["Admin"] in keyboard_texts(markup)
    assert ["Never"] not in keyboard_texts(markup)


async def test_show_para_suffix(context):
    menus = make_menus()
    menus["main"]["layout"][0][0]["show_para"] = "language"
    registry = MenuRegistry(menus, translations=TRANSLATIONS)
    context.user_data["language"] = "de"
    _, markup = await registry.handlers.render(
        make_update(), context, registry.menus["main"]
    )
    assert markup.inline_keyboard[0][0].text == "Sprache (de)"


@pytest.mark.parametrize("is_async", [True, False])
async def test_custom_save_function_by_name_and_additional_setup(context, is_async):
    calls = []

    def sync_save(ctx):
        calls.append((ctx.parameter, ctx.value, ctx.additional_setup))

    async def async_save(ctx):
        sync_save(ctx)

    menus = make_menus()
    menus["language"]["save_func"] = "custom"
    menus["language"]["additional_setup"] = {"source": "menu"}
    registry = MenuRegistry(
        menus, save_functions={"custom": async_save if is_async else sync_save}
    )
    await registry.handlers.on_callback(press(registry, "language", 0, 0), context)
    assert calls == [("language", "de", {"source": "menu"})]


async def test_save_function_as_callable(context):
    menus = make_menus()
    seen = []
    menus["language"]["save_func"] = lambda ctx: seen.append(ctx.value)
    registry = MenuRegistry(menus)
    await registry.handlers.on_callback(press(registry, "language", 0, 0), context)
    assert seen == ["de"]


async def test_save_error_is_wrapped(context):
    def broken(ctx):
        raise RuntimeError("db down")

    menus = make_menus()
    menus["language"]["save_func"] = broken
    registry = MenuRegistry(menus)
    with pytest.raises(SaveFunctionError, match="broken") as info:
        await registry.handlers.on_callback(press(registry, "language", 0, 0), context)
    assert isinstance(info.value.__cause__, RuntimeError)


async def test_not_modified_is_ignored_other_errors_raise(registry, context):
    update = press(registry, "main", 0, 0)
    edit = update.callback_query.edit_message_text
    edit.side_effect = BadRequest("Message is not modified: ...")
    await registry.handlers.on_callback(update, context)

    edit.side_effect = BadRequest("Chat not found")
    with pytest.raises(BadRequest):
        await registry.handlers.on_callback(update, context)


async def test_language_order(registry, context):
    handlers = registry.handlers
    assert await handlers.language(make_update(language_code="fr"), context) == "fr"
    assert await handlers.language(make_update(language_code=None), context) == "en"
    context.user_data["language"] = "DE"
    assert await handlers.language(make_update(language_code="fr"), context) == "DE"

    handlers.language_getter = AsyncMock(return_value="it")
    assert await handlers.language(make_update(), context) == "it"


@pytest.fixture
def image_registry(tmp_path):
    image = tmp_path / "menu.png"
    image.write_bytes(b"png")
    menus = make_menus()
    menus["language"]["image_path"] = str(image)
    return MenuRegistry(menus, translations=TRANSLATIONS)


async def test_text_to_photo_menu_sends_new_message(image_registry, context):
    update = press(image_registry, "main", 0, 0)
    await image_registry.handlers.on_callback(update, context)
    update.callback_query.delete_message.assert_awaited_once()
    assert context.bot.send_photo.await_args.kwargs["caption"] == "Sprache"


async def test_photo_menu_edits_media(image_registry, context):
    update = press(image_registry, "language", 0, 0, photo=True)
    await image_registry.handlers.on_callback(update, context)
    media = update.callback_query.edit_message_media.await_args.args[0]
    assert media.caption.startswith("Sprache")


async def test_inaccessible_message_sends_new_menu(registry, context):
    update = press(registry, "main", 0, 0, message=False)
    await registry.handlers.on_callback(update, context)
    assert context.bot.send_message.await_args.args[1] == "Sprache"


async def test_title_fallbacks(context):
    registry = MenuRegistry(
        {"main": {"title": "<b>Hi</b>", "layout": []}, "bare": {"layout": []}}
    )
    render = registry.handlers.render
    assert (await render(make_update(), context, registry.menus["main"]))[0] == (
        "<b>Hi</b>"
    )
    assert (await render(make_update(), context, registry.menus["bare"]))[0] == "bare"


async def test_other_user_cannot_press(registry, context):
    update = press(registry, "language", 0, 0, owner=99)
    await registry.handlers.on_callback(update, context)
    update.callback_query.answer.assert_awaited_once()
    update.callback_query.edit_message_text.assert_not_awaited()
    assert context.user_data == {}


async def test_replaced_keyboard_is_dropped_from_cache(registry, context):
    update = press(registry, "main", 0, 0)
    context.drop_callback_data.side_effect = KeyError
    await registry.handlers.on_callback(update, context)
    context.drop_callback_data.assert_called_once_with(update.callback_query)


async def test_close_inaccessible_message_does_nothing(registry, context):
    update = press(registry, "main", 2, 0, message=False)
    await registry.handlers.on_callback(update, context)
    update.callback_query.delete_message.assert_not_awaited()


@pytest.mark.parametrize("is_async", [False, True])
async def test_title_func_sync_and_async_wins_over_title(context, is_async):
    def sync_title(update, context, store):
        return f"Live {update.effective_user.id}"

    async def async_title(update, context, store):
        return sync_title(update, context, store)

    menus = make_menus()
    menus["main"]["title"] = "static"
    menus["main"]["title_func"] = async_title if is_async else sync_title
    registry = MenuRegistry(menus, translations=TRANSLATIONS)
    text, _ = await registry.handlers.render(
        make_update(), context, registry.menus["main"]
    )
    assert text == "Live 7"


async def test_title_func_keeps_show_settings(context):
    menus = make_menus()
    menus["language"]["title_func"] = lambda *a: "Live"
    registry = MenuRegistry(menus, translations=TRANSLATIONS)
    context.user_data["language"] = "de"
    text, _ = await registry.handlers.render(
        make_update(), context, registry.menus["language"]
    )
    assert text == "Live\n(selected: <b>de</b>)"


async def test_title_func_error_propagates(context):
    def broken(update, context, store):
        raise RuntimeError("boom")

    menus = make_menus()
    menus["main"]["title_func"] = broken
    registry = MenuRegistry(menus)
    with pytest.raises(RuntimeError, match="boom"):
        await registry.handlers.render(make_update(), context, registry.menus["main"])


async def test_title_func_runs_before_visible(context):
    calls = []

    def title(update, context, store):
        calls.append("title")
        return "Live"

    def visible(update, context, store):
        calls.append("visible")
        return True

    menus = make_menus()
    menus["main"]["title_func"] = title
    menus["main"]["layout"][0][0]["visible"] = visible
    registry = MenuRegistry(menus)
    await registry.handlers.render(make_update(), context, registry.menus["main"])
    assert calls == ["title", "visible"]
