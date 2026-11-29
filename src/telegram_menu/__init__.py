"""
Telegram Menu Package

A Python package for creating complex button menus for Telegram chat bots.

This package enables you to design Telegram bot menus through configuration
files rather than code, making it easy to create and maintain complex menu
structures.

Features:
- Design menus through configuration (not code)
- Support for nested menu hierarchies
- Built-in language/translation support
- Flexible save functions for user preferences
- Easy integration with python-telegram-bot

Example usage:
    from telegram_menu import (
        MenuRegistry,
        MenuConfig,
        ButtonConfig,
        ButtonAction,
    )

    # Define your menus
    menus = {
        'main': MenuConfig(
            menu_id='main',
            title='Main Menu',
            layout=[[
                ButtonConfig(
                    text='Settings',
                    target_menu='settings',
                    action=ButtonAction.NAVIGATE
                )
            ]]
        )
    }

    # Create the registry - no adapter required. User data lives in
    # context.user_data; pass a custom UserDataStore for your own database.
    registry = MenuRegistry()
    registry.register_menus(menus)

    # Register with your bot
    registry.register_with_bot(application)

License: MIT
"""

from .models import (
    ButtonAction,
    ButtonConfig,
    MenuConfig,
    MenuSystemConfig,
    SaveContext,
    parse_callback_data,
)
from .config import (
    TranslationDict,
    TranslationEntry,
    ButtonConfigDict,
    MenuConfigDict,
)
from .keyboard import KeyboardGenerator
from .handlers import MenuHandlerFactory
from .registry import MenuRegistry
from .storage import ContextUserDataStore, LanguageGetter, UserDataStore
from .exceptions import MenuError, MenuConfigError, SaveFunctionError

# Built-in save functions
from .handlers import save_parameter, toggle_parameter

__version__ = "0.1.0"

__all__ = [
    # Models
    "ButtonAction",
    "ButtonConfig",
    "MenuConfig",
    "MenuSystemConfig",
    "SaveContext",
    "parse_callback_data",
    # Config types
    "TranslationDict",
    "TranslationEntry",
    "ButtonConfigDict",
    "MenuConfigDict",
    # Core components
    "KeyboardGenerator",
    "MenuHandlerFactory",
    "MenuRegistry",
    # Storage
    "UserDataStore",
    "ContextUserDataStore",
    "LanguageGetter",
    # Built-in functions
    "save_parameter",
    "toggle_parameter",
    # Exceptions
    "MenuError",
    "MenuConfigError",
    "SaveFunctionError",
]
