"""Data models and the loader that turns a menu dict into them."""

import zlib
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from telegram import Update
from telegram.ext import ContextTypes

from .config import (
    SPECIAL_TARGETS,
    ButtonAction,
    SaveFunc,
    TitleFunc,
    TranslationDict,
    VisibleFunc,
)
from .exceptions import MenuConfigError
from .storage import UserDataStore


@dataclass(frozen=True)
class MenuCallback:
    """The callback_data object attached to every menu button.

    PTB's arbitrary callback data keeps it on the server and sends Telegram
    only a random id. The handler looks the button up by position, so a
    client cannot inject values.

    Attributes:
        menu_id: Menu of the button.
        row: Row of the button in the menu layout.
        col: Column of the button in the row.
        key: button_key() of the button. If the menu dict changed and another
            button now sits at (row, col), the keys differ and the press is
            treated as expired.
        user_id: The user the menu was rendered for. Other users cannot
            press it (matters in group chats).
    """

    menu_id: str
    row: int
    col: int
    key: int
    user_id: int | None


@dataclass
class ButtonConfig:
    """One button. See ButtonConfigDict for what each field does."""

    text: str | None = None
    translation_key: str | None = None
    target_menu: str | None = None
    action: ButtonAction = ButtonAction.NAVIGATE
    value: Any = None
    parameter: str | None = None
    visible: VisibleFunc | None = None
    show_para: str | None = None


@dataclass
class MenuConfig:
    """One menu. See MenuConfigDict for what each field does."""

    menu_id: str
    title: str | None = None
    title_key: str | None = None
    title_func: TitleFunc | None = None
    image_path: str | None = None
    layout: list[list[ButtonConfig]] = field(default_factory=list)
    parameter: str | None = None
    save_func: str | SaveFunc | None = None
    show_settings: bool = False
    additional_setup: dict[str, Any] = field(default_factory=dict)
    parent_menu: str | None = None

    def button_at(self, row: int, col: int) -> ButtonConfig | None:
        """Return the button at layout[row][col], or None if there is none."""
        if 0 <= row < len(self.layout) and 0 <= col < len(self.layout[row]):
            return self.layout[row][col]
        return None


@dataclass
class SaveContext:
    """Everything a save function gets to work with.

    Attributes:
        update: The Telegram update of the button press.
        context: The handler context.
        store: The user data store of the registry.
        parameter: The parameter to save.
        value: The button's value (None for toggle buttons).
        button_config: The pressed button.
        menu_config: The menu the button belongs to.
        additional_setup: The menu's additional_setup dict.
    """

    update: Update
    context: ContextTypes.DEFAULT_TYPE
    store: UserDataStore
    parameter: str
    value: Any
    button_config: ButtonConfig
    menu_config: MenuConfig
    additional_setup: dict[str, Any]


def button_key(button: ButtonConfig) -> int:
    """Return a fingerprint of a button that stays the same across restarts."""
    parts = (
        button.text,
        button.translation_key,
        button.target_menu,
        button.action.value,
        button.parameter,
        repr(button.value),
    )
    return zlib.crc32(repr(parts).encode())


def translate(
    translations: TranslationDict, key: str, language: str, default_language: str
) -> str:
    """Look up key in language, then default_language, ignoring case.

    Returns the key itself if no translation exists, so a missing entry is
    visible but does not crash the bot.
    """
    entry = {code.lower(): text for code, text in translations.get(key, {}).items()}
    return entry.get(language.lower()) or entry.get(default_language.lower()) or key


_BUTTON_KEYS = {f.name for f in fields(ButtonConfig)}
_MENU_KEYS = {f.name for f in fields(MenuConfig)} - {"menu_id"}
_BUTTON_STR_KEYS = ("text", "translation_key", "target_menu", "parameter", "show_para")
_MENU_STR_KEYS = ("title", "title_key", "image_path", "parameter", "parent_menu")


def load_menus(
    raw: Mapping[str, Mapping[str, Any]], save_functions: Mapping[str, SaveFunc]
) -> dict[str, MenuConfig]:
    """Turn a menu dict into MenuConfig objects and check it.

    Args:
        raw: ``{menu_id: MenuConfigDict}``
        save_functions: Names that a menu's ``save_func`` may refer to.

    Returns:
        ``{menu_id: MenuConfig}``

    Raises:
        MenuConfigError: On unknown keys, missing button text, invalid
            actions, unknown target/parent menus or save functions, and
            select/toggle buttons without a parameter or value.
    """
    if not isinstance(raw, Mapping) or not raw:
        raise MenuConfigError("Menus must be a non-empty dict {menu_id: menu}")
    menus = {menu_id: _load_menu(menu_id, spec) for menu_id, spec in raw.items()}
    for menu in menus.values():
        _check_links(menu, menus, save_functions)
    return menus


def _check_keys(
    spec: Mapping[str, Any], allowed: set[str], str_keys: tuple[str, ...], where: str
) -> None:
    unknown = set(spec) - allowed
    if unknown:
        raise MenuConfigError(
            f"{where}: unknown key(s) {sorted(unknown)}, allowed: {sorted(allowed)}"
        )
    for key in str_keys:
        if key in spec and not isinstance(spec[key], str):
            raise MenuConfigError(f"{where}: {key!r} must be a string")


def _load_menu(menu_id: str, spec: Mapping[str, Any]) -> MenuConfig:
    where = f"menu {menu_id!r}"
    if not isinstance(spec, Mapping):
        raise MenuConfigError(f"{where}: must be a dict")
    _check_keys(spec, _MENU_KEYS, _MENU_STR_KEYS, where)
    if not isinstance(spec.get("additional_setup", {}), Mapping):
        raise MenuConfigError(f"{where}: 'additional_setup' must be a dict")
    title_func = spec.get("title_func")
    if title_func is not None and not callable(title_func):
        raise MenuConfigError(f"{where}: 'title_func' must be a function")
    image_path = spec.get("image_path")
    if image_path is not None and not Path(image_path).is_file():
        raise MenuConfigError(f"{where}: image_path {image_path!r} is not a file")
    rows = spec.get("layout", [])
    if not isinstance(rows, list) or not all(isinstance(r, list) for r in rows):
        raise MenuConfigError(f"{where}: 'layout' must be a list of rows (lists)")
    layout = [
        [_load_button(b, f"{where}, button [{r}][{c}]") for c, b in enumerate(row)]
        for r, row in enumerate(rows)
    ]
    other = {k: v for k, v in spec.items() if k != "layout"}
    return MenuConfig(menu_id=menu_id, layout=layout, **other)


def _load_button(spec: Mapping[str, Any], where: str) -> ButtonConfig:
    if not isinstance(spec, Mapping):
        raise MenuConfigError(f"{where}: must be a dict")
    _check_keys(spec, _BUTTON_KEYS, _BUTTON_STR_KEYS, where)
    try:
        action = ButtonAction(spec.get("action", ButtonAction.NAVIGATE))
    except ValueError:
        choices = [a.value for a in ButtonAction]
        raise MenuConfigError(
            f"{where}: unknown action {spec['action']!r}, use one of {choices}"
        ) from None
    button = ButtonConfig(**{**spec, "action": action})
    if not (button.text or button.translation_key):
        raise MenuConfigError(f"{where}: needs 'text' or 'translation_key'")
    if button.visible is not None and not callable(button.visible):
        raise MenuConfigError(f"{where}: 'visible' must be a function")
    return button


def _check_links(
    menu: MenuConfig,
    menus: Mapping[str, MenuConfig],
    save_functions: Mapping[str, SaveFunc],
) -> None:
    where = f"menu {menu.menu_id!r}"
    if menu.parent_menu is not None and menu.parent_menu not in menus:
        raise MenuConfigError(f"{where}: unknown parent_menu {menu.parent_menu!r}")
    if isinstance(menu.save_func, str):
        if menu.save_func not in save_functions:
            raise MenuConfigError(
                f"{where}: unknown save_func {menu.save_func!r}, "
                f"registered: {sorted(save_functions)}"
            )
    elif menu.save_func is not None and not callable(menu.save_func):
        raise MenuConfigError(f"{where}: 'save_func' must be a name or a function")
    if menu.show_settings and not menu.parameter:
        raise MenuConfigError(f"{where}: 'show_settings' needs a 'parameter'")

    for r, row in enumerate(menu.layout):
        for c, button in enumerate(row):
            bwhere = f"{where}, button [{r}][{c}]"
            target = button.target_menu
            if target is not None and target not in menus:
                if target not in SPECIAL_TARGETS:
                    raise MenuConfigError(f"{bwhere}: unknown target_menu {target!r}")
            if button.action is ButtonAction.NAVIGATE:
                if target is None:
                    raise MenuConfigError(f"{bwhere}: needs a 'target_menu'")
                continue
            if not (button.parameter or menu.parameter):
                raise MenuConfigError(
                    f"{bwhere}: {button.action.value} button needs a 'parameter' "
                    "(on the button or the menu)"
                )
            if button.action is ButtonAction.SELECT and button.value is None:
                raise MenuConfigError(f"{bwhere}: select button needs a 'value'")
