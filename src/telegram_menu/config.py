"""Constants, enums and the dict schema of a menu file.

A menu file is a plain Python dict ``{menu_id: MenuConfigDict}``. The
TypedDicts below document every allowed key; annotate your dict with them
to get type checking in your editor:

    MENUS: dict[str, MenuConfigDict] = {...}
"""

from collections.abc import Awaitable, Callable
from enum import Enum
from typing import TYPE_CHECKING, Any, TypedDict

from telegram import Update
from telegram.ext import ContextTypes

from .storage import UserDataStore

if TYPE_CHECKING:
    from .models import SaveContext


class ButtonAction(str, Enum):
    """What happens when a button is pressed.

    NAVIGATE: show ``target_menu``.
    SELECT: save ``value`` with the menu's save function, then show
        ``target_menu`` (or the same menu again if it is not set).
    TOGGLE: flip the parameter with ``toggle_parameter``, then show
        ``target_menu`` (or the same menu again).
    """

    NAVIGATE = "navigate"
    SELECT = "select"
    TOGGLE = "toggle"


BACK = "_back"
"""Special target: the menu's ``parent_menu``, or the root menu."""
CLOSE = "_close"
"""Special target: delete the menu message."""
ROOT = "_root"
"""Special target: the root menu."""
SPECIAL_TARGETS = frozenset({BACK, CLOSE, ROOT})

TranslationDict = dict[str, dict[str, str]]
"""``{translation_key: {language_code: text}}``"""

SaveFunc = Callable[["SaveContext"], Awaitable[None] | None]
"""A save function takes a SaveContext. It may be sync or async."""

VisibleFunc = Callable[
    [Update, ContextTypes.DEFAULT_TYPE, UserDataStore], bool | Awaitable[bool]
]
"""Decides if a button is shown. It may be sync or async."""

TitleFunc = Callable[
    [Update, ContextTypes.DEFAULT_TYPE, UserDataStore], str | Awaitable[str]
]
"""Builds a menu title on every render. It may be sync or async."""


class ButtonConfigDict(TypedDict, total=False):
    """One button. Needs ``text`` or ``translation_key``."""

    text: str
    translation_key: str
    target_menu: str  # a menu id or one of _back, _close, _root
    action: str  # "navigate" (default), "select" or "toggle"
    value: Any  # value saved by a "select" button
    parameter: str  # overrides the menu's parameter for this button
    visible: VisibleFunc
    show_para: str  # append the user's current value of this parameter


class MenuConfigDict(TypedDict, total=False):
    """One menu. The menu id is the key in the outer dict."""

    title: str  # HTML is allowed (parse mode is HTML)
    title_key: str
    title_func: TitleFunc  # builds the title on every render; wins over title
    image_path: str  # send the menu as a photo with the title as caption
    layout: list[list[ButtonConfigDict]]
    parameter: str  # parameter saved by this menu's select/toggle buttons
    save_func: str | SaveFunc  # name of a registered function, or the function
    show_settings: bool  # show the current value of parameter under the title
    additional_setup: dict[str, Any]  # extra data saved together with a value
    parent_menu: str  # where _back goes
