"""Build complex inline button menus for python-telegram-bot from one dict.

Example:
    from telegram.ext import Application
    from telegram_menu import MenuRegistry

    MENUS = {
        "main": {
            "title": "Main menu",
            "layout": [[{"text": "Settings", "target_menu": "settings"}]],
        },
        "settings": {
            "title": "Settings",
            "layout": [[{"text": "Back", "target_menu": "_back"}]],
            "parent_menu": "main",
        },
    }

    application = (
        Application.builder().token(TOKEN).arbitrary_callback_data(True).build()
    )
    MenuRegistry(MENUS).register_with_bot(application)  # /setup opens "main"
    application.run_polling()
"""

from .config import (
    BACK,
    CLOSE,
    ROOT,
    ButtonAction,
    ButtonConfigDict,
    MenuConfigDict,
    SaveFunc,
    TitleFunc,
    TranslationDict,
)
from .exceptions import MenuConfigError, MenuError, SaveFunctionError
from .handlers import MenuHandlers, save_parameter, toggle_parameter
from .models import ButtonConfig, MenuCallback, MenuConfig, SaveContext
from .registry import MenuRegistry
from .storage import ContextUserDataStore, LanguageGetter, UserDataStore

__version__ = "0.2.0"

__all__ = [
    "BACK",
    "CLOSE",
    "ROOT",
    "ButtonAction",
    "ButtonConfig",
    "ButtonConfigDict",
    "ContextUserDataStore",
    "LanguageGetter",
    "MenuCallback",
    "MenuConfig",
    "MenuConfigDict",
    "MenuConfigError",
    "MenuError",
    "MenuHandlers",
    "MenuRegistry",
    "SaveContext",
    "SaveFunc",
    "SaveFunctionError",
    "TitleFunc",
    "TranslationDict",
    "UserDataStore",
    "save_parameter",
    "toggle_parameter",
]
