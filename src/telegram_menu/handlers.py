"""Telegram handlers that show menus and react to button presses.

Also contains the built-in save functions ``save_parameter`` and
``toggle_parameter``.
"""

import html
import inspect
from collections.abc import Awaitable, Mapping
from contextlib import suppress
from pathlib import Path
from typing import TypeVar, cast

from telegram import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from .config import BACK, CLOSE, ROOT, ButtonAction, SaveFunc, TranslationDict
from .exceptions import SaveFunctionError
from .models import (
    ButtonConfig,
    MenuCallback,
    MenuConfig,
    SaveContext,
    button_key,
    translate,
)
from .storage import LanguageGetter, UserDataStore

T = TypeVar("T")


async def _resolve(value: T | Awaitable[T]) -> T:
    """Await value if a sync-or-async user callback returned an awaitable."""
    if inspect.isawaitable(value):
        return cast(T, await value)
    return value


async def save_parameter(ctx: SaveContext) -> None:
    """Save the button's value, plus the menu's additional_setup."""
    data = {ctx.parameter: ctx.value, **ctx.additional_setup}
    await ctx.store.save(ctx.update, ctx.context, data)


async def toggle_parameter(ctx: SaveContext) -> None:
    """Flip the parameter, plus save the menu's additional_setup.

    A bool flips to the other bool. Anything else switches between the
    strings "yes" and "no"; an unset parameter becomes "yes".
    """
    current = await ctx.store.get(ctx.update, ctx.context, ctx.parameter)
    if isinstance(current, bool):
        new_value: bool | str = not current
    else:
        new_value = "no" if current == "yes" else "yes"
    data = {ctx.parameter: new_value, **ctx.additional_setup}
    await ctx.store.save(ctx.update, ctx.context, data)


class MenuHandlers:
    """The runtime side of a MenuRegistry: renders menus, handles presses.

    Created by MenuRegistry; use ``registry.handlers.send_menu`` to open a
    menu from your own handlers.
    """

    def __init__(
        self,
        menus: Mapping[str, MenuConfig],
        *,
        root_menu: str,
        translations: TranslationDict,
        store: UserDataStore,
        language_getter: LanguageGetter | None,
        save_functions: Mapping[str, SaveFunc],
        default_language: str,
    ) -> None:
        """Store the already validated configuration."""
        self.menus = menus
        self.root_menu = root_menu
        self.translations = translations
        self.store = store
        self.language_getter = language_getter
        self.save_functions = save_functions
        self.default_language = default_language

    async def language(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
        """Return the user's language.

        Order: language_getter hook, the 'language' value in the store, the
        Telegram client language, default_language.

        Args:
            update: The incoming update.
            context: The handler context.

        Returns:
            A language code as used in the translations, e.g. "de".
        """
        if self.language_getter:
            return await _resolve(self.language_getter(update, context))
        stored = await self.store.get(update, context, "language")
        if stored:
            return str(stored)
        user = update.effective_user
        if user and user.language_code:
            return user.language_code[:2]
        return self.default_language

    def _t(self, key: str, language: str) -> str:
        return translate(self.translations, key, language, self.default_language)

    async def _is_visible(
        self, button: ButtonConfig, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> bool:
        if button.visible is None:
            return True
        return bool(await _resolve(button.visible(update, context, self.store)))

    async def render(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE, menu: MenuConfig
    ) -> tuple[str, InlineKeyboardMarkup]:
        """Build the text and the keyboard of a menu for this user.

        Args:
            update: The incoming update (gives the user).
            context: The handler context.
            menu: The menu to render.

        Returns:
            The HTML text and the keyboard. Only visible buttons are included,
            and they only work for the user of update.

        The title (including ``title_func``) is built before any ``visible``
        function is called, so a ``title_func`` may prepare data that the
        ``visible`` functions of the same menu read. Errors in ``title_func``
        propagate.
        """
        language = await self.language(update, context)
        if menu.title_func:
            text = await _resolve(menu.title_func(update, context, self.store))
        elif menu.title:
            text = menu.title
        elif menu.title_key:
            text = self._t(menu.title_key, language)
        else:
            text = menu.menu_id
        if menu.show_settings and menu.parameter:
            selected = await self.store.get(update, context, menu.parameter)
            if selected is not None:
                label = self._t("selected", language)
                text += f"\n({label}: <b>{html.escape(str(selected))}</b>)"

        user_id = update.effective_user.id if update.effective_user else None
        rows = []
        for r, row in enumerate(menu.layout):
            buttons = []
            for c, button in enumerate(row):
                if not await self._is_visible(button, update, context):
                    continue
                label = button.text or self._t(button.translation_key or "", language)
                if button.show_para:
                    value = await self.store.get(update, context, button.show_para)
                    if value is not None:
                        label += f" ({value})"
                data = MenuCallback(menu.menu_id, r, c, button_key(button), user_id)
                buttons.append(InlineKeyboardButton(label, callback_data=data))
            if buttons:
                rows.append(buttons)
        return text, InlineKeyboardMarkup(rows)

    async def send_menu(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        menu_id: str | None = None,
    ) -> None:
        """Send a menu as a new message.

        This is the handler of the start command. Call it from your own
        handlers to open any menu.

        Args:
            update: The incoming update (gives the chat and the user).
            context: The handler context.
            menu_id: The menu to send. Default: the root menu.

        Raises:
            KeyError: If menu_id is not a registered menu.
        """
        menu = self.menus[menu_id or self.root_menu]
        chat = update.effective_chat
        if chat is None:
            return
        text, markup = await self.render(update, context, menu)
        if menu.image_path:
            await context.bot.send_photo(
                chat.id,
                Path(menu.image_path),
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
        else:
            await context.bot.send_message(
                chat.id, text, parse_mode=ParseMode.HTML, reply_markup=markup
            )

    async def on_callback(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Handle a press on a menu button.

        Args:
            update: An update whose callback_query.data is a MenuCallback.
            context: The handler context.

        Raises:
            SaveFunctionError: If the save function of the button fails.
        """
        query = update.callback_query
        if query is None or not isinstance(query.data, MenuCallback):
            return
        data = query.data
        await query.answer()
        user = update.effective_user
        if data.user_id is not None and (user is None or user.id != data.user_id):
            # In groups, only the user who opened the menu can use it.
            # ponytail: ignored silently; add an alert text if that confuses
            return

        menu = self.menus.get(data.menu_id)
        button = menu.button_at(data.row, data.col) if menu else None
        # The menu dict changed since the keyboard was sent, or the button
        # was hidden in the meantime (e.g. an admin-only button).
        if (
            menu is None
            or button is None
            or button_key(button) != data.key
            or not await self._is_visible(button, update, context)
        ):
            await self._reset(update, context)
            return

        if button.action is not ButtonAction.NAVIGATE:
            await self._save(update, context, menu, button)

        target = button.target_menu
        if target == CLOSE:
            await self._remove(query)
        else:
            if target is None:
                target = menu.menu_id
            elif target == BACK:
                target = menu.parent_menu or self.root_menu
            elif target == ROOT:
                target = self.root_menu
            await self._show(update, context, self.menus[target])
        self._forget(context, query)

    async def on_expired(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Handle a press on a button PTB no longer knows: show the root menu.

        Happens after a bot restart without persistence, or when the button
        dropped out of PTB's cache (1024 menu screens across all users).

        Args:
            update: An update whose callback_query.data is InvalidCallbackData.
            context: The handler context.
        """
        query = update.callback_query
        if query is None:
            return
        await query.answer()
        await self._reset(update, context)

    async def _reset(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await self._show(update, context, self.menus[self.root_menu])
        self._forget(context, cast(CallbackQuery, update.callback_query))

    @staticmethod
    def _forget(context: ContextTypes.DEFAULT_TYPE, query: CallbackQuery) -> None:
        """Drop the replaced keyboard from PTB's cache so it does not fill up."""
        with suppress(KeyError):
            context.drop_callback_data(query)

    async def _save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        menu: MenuConfig,
        button: ButtonConfig,
    ) -> None:
        func: SaveFunc
        if button.action is ButtonAction.TOGGLE:
            func = toggle_parameter
        elif isinstance(menu.save_func, str):
            func = self.save_functions[menu.save_func]
        else:
            func = menu.save_func or save_parameter
        save_context = SaveContext(
            update=update,
            context=context,
            store=self.store,
            # load_menus guarantees a parameter for select/toggle buttons
            parameter=cast(str, button.parameter or menu.parameter),
            value=button.value,
            button_config=button,
            menu_config=menu,
            additional_setup=menu.additional_setup,
        )
        try:
            await _resolve(func(save_context))
        except Exception as exc:
            name = getattr(func, "__name__", repr(func))
            raise SaveFunctionError(
                f"Save function {name!r} failed in menu {menu.menu_id!r}"
            ) from exc

    async def _show(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE, menu: MenuConfig
    ) -> None:
        """Replace the pressed menu message with menu."""
        query = cast(CallbackQuery, update.callback_query)
        message = query.message
        # A text message cannot become a photo (or back), so those get
        # replaced by a new message.
        if not isinstance(message, Message) or bool(message.photo) != bool(
            menu.image_path
        ):
            await self._remove(query)
            await self.send_menu(update, context, menu.menu_id)
            return

        text, markup = await self.render(update, context, menu)
        try:
            if menu.image_path:
                # ponytail: re-uploads the image on every press; cache the
                # returned file_id if that gets slow
                await query.edit_message_media(
                    InputMediaPhoto(
                        Path(menu.image_path),
                        caption=text,
                        parse_mode=ParseMode.HTML,
                    ),
                    reply_markup=markup,
                )
            else:
                await query.edit_message_text(
                    text, parse_mode=ParseMode.HTML, reply_markup=markup
                )
        except BadRequest as exc:
            if "not modified" not in exc.message.lower():
                raise

    @staticmethod
    async def _remove(query: CallbackQuery) -> None:
        """Delete the menu message; messages older than 48h only lose buttons."""
        if not isinstance(query.message, Message):
            return  # inaccessible (too old) or inline message: nothing to delete
        try:
            await query.delete_message()
        except BadRequest:
            with suppress(BadRequest):
                await query.edit_message_reply_markup(None)
