# Telegram Button Menu Package - Implementation Plan

> ## Status and decisions (2026-11-29)
>
> Version 0.1.0 is implemented. The README is the user documentation.
> Where this plan and the code differ, these decisions win:
>
> - **Callback data:** buttons carry `MenuCallback(menu_id, row, col)`
>   through PTB's `arbitrary_callback_data`. There is no string or base64
>   format. The application must be built with
>   `.arbitrary_callback_data(True)`.
> - **Menu file:** a plain Python dict `{menu_id: MenuConfigDict}` that uses
>   the Appendix A schema. The Phase 1 keys (`pattern`, `keyboard_layout`,
>   `text_id`, `heading_id`, `save_func_call`) are **not** accepted.
> - **Modules:** `handlers.py` has `MenuHandlers` (instead of
>   `MenuHandlerFactory`) and the save functions. `keyboard.py` was removed:
>   building the keyboard is part of `MenuHandlers.render`, because the
>   visibility callbacks are async.
> - **Registry:** pass `save_functions` to the `MenuRegistry(...)`
>   constructor, because the menus are checked there. One callback handler
>   serves all menus, so there is no per-menu regex pattern.
> - **Back button:** `_back` goes to the menu's `parent_menu`, or to the root
>   menu. There is no per-user history.
> - **Not implemented (YAGNI):** Appendix C TranslationManager,
>   JSON/YAML menu files.
> - **Python 3.10+** (3.9 is end-of-life). python-telegram-bot 22.x.

## Executive Summary

Transform the existing menu system from `examples/menu.py` and `examples/example_main.py` into a reusable Python package called `telegram-menu` that enables simple creation of complex button menus for Telegram chat bot applications using the `python-telegram-bot` library.

**Key Design Principle:** Menus should be designed by a single structure file (configuration), not through code.

---

## Current State Analysis

### Existing Components (from examples/menu.py)

1. **Menu Items Dictionary (`menue_items`)**
   - Contains complete menu configurations
   - Each menu has: pattern, keyboard_layout, heading_id, save_func_call, parameter, show_settings, additional_setup
   - Keyboard layout uses nested lists of button dictionaries
   
2. **Core Functions**
   - `keyboard_generator()`: Creates InlineKeyboardMarkup from layout
   - `create_menu_start()`: Factory for start menu handlers
   - `create_menu_item()`: Factory for menu item handlers
   - `add_menue(bot)`: Registers all handlers with bot

3. **Dependencies**
   - `python-telegram-bot` (v20+)
   - Uses CallbackQueryHandler, CommandHandler
   - InlineKeyboardButton, InlineKeyboardMarkup

4. **Bot Integration**
   - Current: Tightly coupled with custom bot class
   - Methods: `bot._get_user_id()`, `bot._get_user_language()`, `bot.db`
   - Uses `partial()` to bind bot instance to handlers

---

## Target Package Architecture

```
src/telegram_menu/
├── __init__.py          # Public API exports
├── config.py            # Type definitions and constants
├── models.py            # Data models (MenuConfig, ButtonConfig, etc.)
├── keyboard.py          # Keyboard generation logic
├── handlers.py          # Menu handler factories
├── registry.py          # Menu registry and management
├── storage.py           # User data store (Protocol + default)
└── exceptions.py        # Custom exceptions

tests/
├── test_models.py
├── test_keyboard.py
├── test_handlers.py
└── test_integration.py

examples/
├── basic_usage.py
├── advanced_menu.py
└── with_database.py

pyproject.toml
README.md
AGENTS.md
```

---

## Phase 1: Core Data Structures (Priority: HIGH)

### 1.1 Type Definitions (`config.py`)

```python
from typing import TypedDict, List, Dict, Callable, Optional, Any
from enum import Enum

class ButtonConfig(TypedDict, total=False):
    """Configuration for a single menu button."""
    text: Optional[str]  # Direct text
    text_id: Optional[str]  # Key for language dictionary
    callback_data: str  # Data sent when button is pressed
    show_para: Optional[str]  # Parameter to show as suffix

class MenuConfig(TypedDict, total=False):
    """Configuration for a complete menu."""
    pattern: str  # Regex pattern for callback matching
    keyboard_layout: List[List[ButtonConfig]]  # 2D button layout
    heading_id: str  # Key for menu heading text
    heading_text: Optional[str]  # Direct heading text
    save_func: Optional[Callable]  # Function to save user selections
    parameter: Optional[str]  # Parameter name to save
    show_settings: bool  # Whether to display current settings
    additional_setup: Dict[str, Any]  # Additional data to persist
    image_path: Optional[str]  # Image to display with menu

class MenuSystemConfig(TypedDict, total=False):
    """Complete menu system configuration."""
    menus: Dict[str, MenuConfig]
    language_dict: Optional[Dict[str, Dict[str, str]]]
    default_language: str
```

> **Schema note:** the richer configuration schema in **APPENDIX A**
> (`menu_id`, `title_key`, `layout`, `translation_key`, `action`, `value`)
> supersedes the flat keys above. During implementation, consolidate on the
> Appendix A schema and treat the keys above as input aliases.

### 1.2 Data Models (`models.py`)

```python
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

@dataclass
class Button:
    """Represents a menu button."""
    text: str
    callback_data: str
    
@dataclass  
class KeyboardLayout:
    """Represents a keyboard layout."""
    rows: List[List[Button]]
    
@dataclass
class Menu:
    """Represents a menu with all its properties."""
    name: str
    pattern: str
    keyboard_layout: KeyboardLayout
    heading: str
    save_func: Optional[Callable] = None
    parameter: Optional[str] = None
    show_settings: bool = False
    additional_setup: Dict[str, Any] = field(default_factory=dict)
    image_path: Optional[str] = None
```

---

## Phase 2: Keyboard Generation (Priority: HIGH)

### 2.1 Keyboard Generator (`keyboard.py`)

```python
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import Optional

class KeyboardGenerator:
    """Generates Telegram inline keyboards from configurations."""
    
    def __init__(self, language_dict: Optional[Dict[str, Dict[str, str]]] = None):
        self.language_dict = language_dict or {}
    
    def generate(
        self,
        layout: List[List[ButtonConfig]],
        language: str = "EN",
        suffixes: Optional[Dict[str, str]] = None
    ) -> InlineKeyboardMarkup:
        """
        Generate an InlineKeyboardMarkup from button configuration.
        
        Args:
            layout: 2D list of button configurations
            language: Current user language code
            suffixes: Optional suffixes to append to button text
            
        Returns:
            InlineKeyboardMarkup ready to be used with Telegram bot
        """
        button_rows = []
        suffixes = suffixes or {}
        
        for row in layout:
            button_columns = []
            for col in row:
                # Get button text
                if 'text' in col:
                    text = col['text']
                elif 'text_id' in col and col['text_id'] in self.language_dict:
                    text = self.language_dict[col['text_id']].get(language, col['text_id'])
                else:
                    text = col.get('text_id', '')
                
                # Add suffix if specified
                if 'show_para' in col and col['show_para'] in suffixes:
                    text += suffixes[col['show_para']]
                
                button_columns.append(
                    InlineKeyboardButton(text=text, callback_data=col['callback_data'])
                )
            button_rows.append(button_columns)
        
        return InlineKeyboardMarkup(button_rows)
```

---

## Phase 3: Handler Factories (Priority: HIGH)

### 3.1 Handler Types (`handlers.py`)

```python
from pathlib import Path

from telegram import InputMediaPhoto, Update
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes
from typing import Callable, Optional, Any, Dict

import asyncio

from .models import ButtonConfig, MenuConfig, SaveContext
from .storage import LanguageGetter, UserDataStore


class MenuHandlerFactory:
    """Factory for creating menu handlers."""
    
    def __init__(
        self,
        store: UserDataStore,
        language_dict: Optional[Dict] = None,
        language_getter: Optional[LanguageGetter] = None,
        default_language: str = "EN"
    ):
        self.store = store
        self.language_dict = language_dict or {}
        self.language_getter = language_getter
        self.default_language = default_language
        self.keyboard_gen = KeyboardGenerator(self.language_dict)
    
    async def resolve_language(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> str:
        """
        Resolve the user's language.
        
        Order: custom language_getter hook, then the language stored in
        context.user_data['language'], then the Telegram client language,
        then the configured default.
        """
        if self.language_getter:
            return self.language_getter(update, context)
        stored = context.user_data.get('language')
        if stored:
            return stored
        user = update.effective_user
        if user and user.language_code:
            return user.language_code[:2].upper()
        return self.default_language
    
    def create_start_handler(
        self,
        menu_config: MenuConfig
    ) -> Callable:
        """Create a handler for starting a menu."""
        async def start_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
            lang = await self.resolve_language(update, context)
            keyboard = self.keyboard_gen.generate(
                menu_config['keyboard_layout'], 
                lang
            )
            
            message = update.effective_message
            if 'image_path' in menu_config:
                await message.reply_photo(
                    photo=menu_config['image_path'],
                    caption=self._get_heading(menu_config, lang),
                    reply_markup=keyboard
                )
            else:
                await message.reply_text(
                    text=self._get_heading(menu_config, lang),
                    reply_markup=keyboard
                )
        
        return start_menu
    
    def create_menu_item_handler(
        self,
        menu_config: MenuConfig
    ) -> Callable:
        """Create a handler for menu item interactions."""
        async def menu_item_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
            # Execute save function if provided
            if menu_config.get('save_func'):
                await self._execute_save(menu_config, update, context)
            
            lang = await self.resolve_language(update, context)
            
            # Build display message
            disp_message = self._get_heading(menu_config, lang)
            
            if menu_config.get('show_settings'):
                selected = await self.store.get(
                    update, context, menu_config['parameter']
                )
                if selected is not None:
                    disp_message += f'\n(selected: <b>{selected}</b>)'
            
            # Generate suffixes for buttons that show parameters
            suffixes = await self._build_suffixes(menu_config, update, context)
            
            keyboard = self.keyboard_gen.generate(
                menu_config['keyboard_layout'],
                lang,
                suffixes
            )
            
            # Edit the existing message
            query = update.callback_query
            if query:
                await query.answer()
                
                if 'image_path' in menu_config:
                    # Handle image-based menus
                    await query.edit_message_media(
                        media=InputMediaPhoto(
                            media=Path(menu_config['image_path']),
                            caption=disp_message
                        ),
                        reply_markup=keyboard
                    )
                else:
                    await query.edit_message_text(
                        text=disp_message,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        
        return menu_item_handler
    
    def create_end_handler(self) -> Callable:
        """Create a handler to end/close menus."""
        async def end_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
            query = update.callback_query
            if query and query.message:
                await context.bot.delete_message(
                    chat_id=query.message.chat.id,
                    message_id=query.message.message_id
                )
        return end_menu
    
    def _get_heading(self, menu_config: MenuConfig, lang: str) -> str:
        if 'heading_text' in menu_config:
            return menu_config['heading_text']
        elif 'heading_id' in menu_config:
            return self.language_dict.get(menu_config['heading_id'], {}).get(lang, menu_config['heading_id'])
        return ""
    
    async def _execute_save(
        self,
        menu_config: MenuConfig,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        button_config: Optional[ButtonConfig] = None
    ):
        """
        Parse the callback data, build a SaveContext, and run the registered
        save function (sync or async).
        """
        save_func = menu_config.get('save_func')
        parameter = menu_config.get('parameter')
        if save_func is None or not parameter:
            return
        
        # Parse the selected value from the callback data ('param__value')
        value = None
        query = update.callback_query
        if query and query.data and '__' in query.data:
            value = query.data.split('__')[-1]
        
        save_context = SaveContext(
            update=update,
            context=context,
            store=self.store,
            parameter=parameter,
            value=value,
            button_config=button_config or {},
            menu_config=menu_config,
            additional_setup=menu_config.get('additional_setup', {})
        )
        
        if asyncio.iscoroutinefunction(save_func):
            await save_func(save_context)
        else:
            save_func(save_context)
    
    async def _build_suffixes(
        self,
        menu_config: MenuConfig,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE
    ) -> Dict[str, str]:
        suffixes = {}
        for row in menu_config.get('keyboard_layout', []):
            for col in row:
                if 'show_para' in col:
                    para_value = await self.store.get(
                        update,
                        context,
                        col['show_para']
                    )
                    if para_value:
                        suffixes[col['show_para']] = f' ({para_value})'
        return suffixes
```

---

## Phase 4: User Data Store (Priority: HIGH)

### Why this replaced the original BotAdapter design

python-telegram-bot (PTB) already ships the layer the old adapter duplicated:
`context.user_data` / `application.user_data` (per-user storage, keyed by
user id) and persistence backends (`PicklePersistence`, `RedisPersistence`,
or a custom `BasePersistence`). An abstract `BotAdapter` with `get_user_id`,
`get_user_language`, `get_user_data`, `save_user_data` forced every user to
implement a class before the package did anything, sent them down the wrong
path for persistence, and embedded a bug (it keyed on `effective_chat.id`,
which is wrong for user data in groups).

The package therefore talks to a small optional **storage protocol** instead:

- **Zero config**: `ContextUserDataStore` reads and writes
  `context.user_data`; combined with `PicklePersistence`, user selections
  survive restarts with no user code at all.
- **No forced schema**: no `tg_id` key; identity comes from
  `update.effective_user.id` when a store needs it.
- **Small surface**: users with an existing database implement a two-method
  Protocol (structural typing, no inheritance from this package).

### 4.1 Storage Protocol (`storage.py`)

```python
from typing import Any, Callable, Dict, Optional, Protocol, runtime_checkable

from telegram import Update
from telegram.ext import ContextTypes

# Callable that resolves the user's language (optional customization point)
LanguageGetter = Callable[[Update, ContextTypes.DEFAULT_TYPE], str]


@runtime_checkable
class UserDataStore(Protocol):
    """
    Storage for per-user menu state.
    
    Implement this Protocol to integrate an existing database. Because it is
    a Protocol, implementations do not need to inherit from this package.
    """
    
    async def get(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        key: str,
        default: Any = None
    ) -> Any:
        """Return the value stored for this user under key."""
        ...
    
    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: Dict[str, Any]
    ) -> None:
        """Merge data for this user. 'language' is a reserved key."""
        ...


class ContextUserDataStore:
    """
    Default store backed by PTB's context.user_data.
    
    Needs no configuration. PTB keys user_data by user id, so data stays
    per-user even in group chats. To persist it across restarts, add a
    persistence backend when building the application:
    
        application = (
            Application.builder()
            .token(token)
            .persistence(PicklePersistence(filepath="user_data.pickle"))
            .build()
        )
    
    Implementations of UserDataStore that need the user id can read it from
    update.effective_user.id.
    """
    
    async def get(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        key: str,
        default: Any = None
    ) -> Any:
        return context.user_data.get(key, default)
    
    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: Dict[str, Any]
    ) -> None:
        context.user_data.update(data)
```

### 4.2 Built-in Save Functions

The built-in save functions (`save_parameter`, `toggle_parameter`) use the
store through the `SaveContext` object. Their canonical specification is in
**APPENDIX A: Save Function Architecture**. Their signature is a single
`SaveContext` argument; the selected value is parsed from the callback data
by `MenuHandlerFactory._execute_save` (Phase 3).

---

## Phase 5: Menu Registry (Priority: MEDIUM)

### 5.1 Menu Registry (`registry.py`)

```python
from typing import Dict, List, Optional, Callable
from telegram.ext import Application, CallbackQueryHandler, CommandHandler

from .storage import ContextUserDataStore, LanguageGetter, UserDataStore
from .handlers import MenuHandlerFactory, save_parameter, toggle_parameter
from .models import MenuConfig, SaveFunc


class MenuRegistry:
    """
    Registry for managing all menu handlers.
    
    This class provides a clean interface for registering menus with a bot
    and managing the menu lifecycle. No adapter is required: by default user
    data is stored in context.user_data; pass a custom UserDataStore to
    integrate your own database.
    """
    
    def __init__(
        self,
        store: Optional[UserDataStore] = None,
        language_dict: Optional[Dict] = None,
        language_getter: Optional[LanguageGetter] = None,
        translation_manager: Optional['TranslationManager'] = None
    ):
        self.store = store or ContextUserDataStore()
        self.menus: Dict[str, MenuConfig] = {}
        self.handlers: List[Callable] = []
        self.handler_factory = MenuHandlerFactory(
            self.store, language_dict, language_getter
        )
        self.translation_manager = translation_manager
        self.save_functions: Dict[str, SaveFunc] = {
            'save_parameter': save_parameter,
            'toggle_parameter': toggle_parameter,
        }
    
    def register_menu(self, name: str, menu_config: MenuConfig) -> None:
        """Register a menu configuration."""
        self.menus[name] = menu_config
    
    def register_menus(self, menus: Dict[str, MenuConfig]) -> None:
        """Register multiple menu configurations."""
        self.menus.update(menus)
    
    def register_save_function(self, name: str, func: SaveFunc) -> None:
        """Register a save function, see APPENDIX A and B for examples."""
        self.save_functions[name] = func
    
    def build_handlers(self) -> List:
        """Build all menu handlers from registered menus."""
        handlers = []
        
        # Add start menu handlers
        for name, config in self.menus.items():
            if name == 'main':
                start_handler = self.handler_factory.create_start_handler(config)
                handlers.append(CommandHandler('setup', start_handler))
        
        # End handler is registered FIRST: within a group, PTB checks
        # handlers in registration order and the first match wins, so the
        # reserved '^end$' pattern must be checked before menu patterns.
        end_handler = self.handler_factory.create_end_handler()
        handlers.append(CallbackQueryHandler(end_handler, pattern='^end$'))
        
        # Add menu item handlers
        for name, config in self.menus.items():
            menu_handler = self.handler_factory.create_menu_item_handler(config)
            handlers.append(
                CallbackQueryHandler(
                    menu_handler,
                    pattern=config.get('pattern', name)
                )
            )
        
        return handlers
    
    def register_with_bot(self, application: Application) -> None:
        """Register all menu handlers with a Telegram bot application."""
        handlers = self.build_handlers()
        application.add_handlers(handlers)
    
    def get_menu(self, name: str) -> Optional[MenuConfig]:
        """Get a registered menu by name."""
        return self.menus.get(name)
```

---

## Phase 6: Public API (`__init__.py`)

```python
"""
Telegram Menu Package

A Python package for creating complex button menus for Telegram chat bots.

Example usage:
    from telegram_menu import MenuRegistry
    
    # Define your menus
    menus = {
        'main': {
            'pattern': 'main',
            'keyboard_layout': [[{'text': 'Option 1', 'callback_data': 'opt1'}]],
            'heading_id': 'main_heading'
        }
    }
    
    # Create the registry - no adapter required. User data lives in
    # context.user_data; pass a custom UserDataStore for your own database.
    registry = MenuRegistry()
    registry.register_menus(menus)
    
    # Register with your bot
    registry.register_with_bot(your_bot_application)
"""

from .models import Menu, Button, KeyboardLayout, SaveContext
from .config import ButtonConfig, MenuConfig, MenuSystemConfig
from .keyboard import KeyboardGenerator
from .handlers import MenuHandlerFactory
from .registry import MenuRegistry
from .storage import ContextUserDataStore, LanguageGetter, UserDataStore
from .handlers import save_parameter, toggle_parameter

__version__ = "0.1.0"

__all__ = [
    # Models
    'Menu',
    'Button',
    'KeyboardLayout',
    'SaveContext',
    # Config types
    'ButtonConfig',
    'MenuConfig',
    'MenuSystemConfig',
    # Core components
    'KeyboardGenerator',
    'MenuHandlerFactory',
    'MenuRegistry',
    # Storage
    'UserDataStore',
    'ContextUserDataStore',
    'LanguageGetter',
    # Built-in functions
    'save_parameter',
    'toggle_parameter',
]
```

---

## Phase 7: Package Configuration (`pyproject.toml`)

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "telegram-menu"
version = "0.1.0"
description = "A Python package for creating complex button menus for Telegram chat bots"
readme = "README.md"
license = {text = "MIT"}
requires-python = ">=3.9"
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]
keywords = ["telegram", "bot", "menu", "inline-keyboard", "python-telegram-bot"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Topic :: Software Development :: Libraries :: Python Modules",
]

dependencies = [
    "python-telegram-bot>=20.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "black>=23.0",
    "ruff>=0.1",
    "mypy>=1.0",
]

[project.urls]
Homepage = "https://github.com/yourusername/telegram-menu"
Documentation = "https://github.com/yourusername/telegram-menu#readme"
Repository = "https://github.com/yourusername/telegram-menu.git"
Issues = "https://github.com/yourusername/telegram-menu/issues"

[tool.setuptools.packages.find]
where = ["src"]

[tool.black]
line-length = 88
target-version = ["py39", "py310", "py311"]

[tool.ruff]
line-length = 88
select = ["E", "F", "I", "N", "W", "UP"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.9"
warn_return_any = true
warn_unused_configs = true
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
python_functions = ["test_*"]
```

---

## Phase 8: Example Usage

### 8.1 Basic Example (`examples/basic_usage.py`)

```python
"""
Basic example of using telegram-menu package.
"""

from telegram_menu import MenuRegistry
from telegram.ext import Application
import os

# Define menu configuration
menus = {
    'main': {
        'pattern': '^main$',
        'keyboard_layout': [
            [{'text': 'Language', 'callback_data': 'language'}],
            [{'text': 'Settings', 'callback_data': 'settings'}],
            [{'text': 'Close', 'callback_data': 'end'}]
        ],
        'heading_text': 'Main Menu'
    },
    'language': {
        'pattern': '^language$',
        'keyboard_layout': [
            [{'text': 'English', 'callback_data': 'language__EN'}],
            [{'text': 'German', 'callback_data': 'language__DE'}],
            [{'text': 'Back', 'callback_data': 'main'}]
        ],
        'heading_text': 'Select Language',
        'save_func': 'save_parameter',
        'parameter': 'language',
        'show_settings': True
    }
}

# Create and configure bot.
# Note: run_polling() manages its own event loop, so do not wrap it
# in asyncio.run().
def main():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    # Persistence (optional): keeps user selections across restarts.
    # Without it, context.user_data still works while the bot is running.
    from telegram.ext import PicklePersistence
    application = (
        Application.builder()
        .token(token)
        .persistence(PicklePersistence(filepath="user_data.pickle"))
        .build()
    )
    
    # Create the registry - no adapter required. User data is stored in
    # context.user_data. To use your own database instead, pass a store
    # implementing the UserDataStore protocol (see 8.3):
    # registry = MenuRegistry(store=MyDatabaseStore(db))
    registry = MenuRegistry()
    registry.register_menus(menus)
    
    # Register menus with bot
    registry.register_with_bot(application)
    
    # Start the bot
    application.run_polling()

if __name__ == '__main__':
    main()
```

### 8.2 Migration from Current Code

The user can migrate their existing code by:

1. Moving `menue_items` dictionary to a separate configuration file
2. Keeping `context.user_data` as storage (default), or passing a custom
   `UserDataStore` implementation for their existing database
3. Using the `MenuRegistry` to register all menus

### 8.3 Custom Storage Example (`examples/with_database.py`)

For bots that already have their own database. Only two methods needed, no
inheritance from the package:

```python
"""
Using telegram-menu with an existing database.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram_menu import MenuRegistry, UserDataStore  # UserDataStore for type checkers


class MyDatabaseStore:
    """
    Implements the UserDataStore protocol (structural typing).

    No 'tg_id' key needed: the user id comes from update.effective_user.id
    whenever the store requires it.
    """

    def __init__(self, db):
        self.db = db

    async def get(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        key: str,
        default=None
    ):
        return await self.db.get_user_value(
            update.effective_user.id, key, default
        )

    async def save(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        data: dict
    ) -> None:
        await self.db.update_user(update.effective_user.id, data)


registry = MenuRegistry(store=MyDatabaseStore(my_db))
```

---

## Phase 9: Testing Strategy

### Unit Tests

```python
# tests/test_models.py
import pytest
from telegram_menu.models import Menu, Button, KeyboardLayout

def test_button_creation():
    button = Button(text="Test", callback_data="test_cb")
    assert button.text == "Test"
    assert button.callback_data == "test_cb"

def test_menu_creation():
    layout = KeyboardLayout(rows=[[Button(text="A", callback_data="a")]])
    menu = Menu(
        name="test",
        pattern="test",
        keyboard_layout=layout,
        heading="Test Menu"
    )
    assert menu.name == "test"
    assert len(menu.keyboard_layout.rows) == 1
```

```python
# tests/test_keyboard.py
import pytest
from telegram_menu.keyboard import KeyboardGenerator
from telegram_menu.models import ButtonConfig

@pytest.mark.asyncio
async def test_keyboard_generation():
    gen = KeyboardGenerator()
    layout = [
        [{'text': 'Button 1', 'callback_data': 'b1'}]
    ]
    keyboard = gen.generate(layout, language="EN")
    assert len(keyboard.inline_keyboard) == 1
    assert len(keyboard.inline_keyboard[0]) == 1
    assert keyboard.inline_keyboard[0][0].text == "Button 1"
```

### Integration Tests

```python
# tests/test_integration.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from telegram_menu import MenuRegistry
from telegram import Update, CallbackQuery

@pytest.mark.asyncio
async def test_menu_registration():
    # No adapter needed: the default store uses context.user_data
    registry = MenuRegistry()
    
    menus = {
        'main': {
            'pattern': 'main',
            'keyboard_layout': [[{'text': 'Test', 'callback_data': 'test'}]],
            'heading_text': 'Main'
        }
    }
    
    registry.register_menus(menus)
    handlers = registry.build_handlers()
    
    assert len(handlers) > 0
```

---

## Phase 10: Documentation

### README.md

```markdown
# telegram-menu

A Python package for creating complex button menus for Telegram chat bots.

## Features

- Design menus through configuration, not code
- Support for nested menu hierarchies
- Built-in language/translation support
- Flexible save functions for user preferences
- Easy integration with python-telegram-bot

## Installation

```bash
pip install telegram-menu
```

## Quick Start

See [examples/basic_usage.py](examples/basic_usage.py) for a complete working example.

## Configuration

Menus are defined using a simple dictionary structure:

```python
menus = {
    'main': {
        'pattern': '^main$',
        'keyboard_layout': [
            [{'text': 'Option 1', 'callback_data': 'opt1'}]
        ],
        'heading_text': 'Main Menu'
    }
}
```

## License

MIT License
```

### API Documentation

- Complete API reference in docstrings
- Google-style docstrings for all public APIs
- Type hints for IDE support

---

## Implementation Timeline

| Phase | Description | Estimated Duration | Priority |
|-------|-------------|-------------------|----------|
| 1 | Core data structures | 2-4 hours | HIGH |
| 2 | Keyboard generation | 2-3 hours | HIGH |
| 3 | Handler factories | 3-5 hours | HIGH |
| 4 | User data store | 2-3 hours | HIGH |
| 5 | Menu registry | 2-3 hours | MEDIUM |
| 6 | Public API | 1-2 hours | HIGH |
| 7 | Package configuration | 1-2 hours | HIGH |
| 8 | Example usage | 2-3 hours | MEDIUM |
| 9 | Unit tests | 3-5 hours | MEDIUM |
| 10 | Documentation | 2-3 hours | MEDIUM |
| **Total** | | **20-35 hours** | |

---

## Dependencies & Constraints

### Runtime Dependencies
- Python 3.9+
- python-telegram-bot >= 20.0

### Development Dependencies
- pytest
- pytest-asyncio
- black
- ruff
- mypy
- types-python-telegram-bot

### Key Design Decisions

1. **Configuration over Code**: Menus are defined as data structures, not Python classes
2. **Storage over Adapter**: User data goes through a small optional `UserDataStore` protocol; the default (`ContextUserDataStore`) uses PTB's `context.user_data`, so persistence comes from PTB's `PicklePersistence`/`RedisPersistence` with no user code. Users with an existing database implement the two-method protocol instead.
3. **Async-First**: All handlers are async to work with python-telegram-bot v20+
4. **Type Safety**: Full type hints for better IDE support
5. **Flexibility**: Support for both simple and complex menu scenarios

---

## Next Steps

Following the AGENTS.md workflow:

1. ✅ Understand the objective (done)
2. ✅ Ask clarifying questions (implied by analysis)
3. ✅ Create a plan (this document)
4. ⏳ Present the plan and allow Review (current step)
5. Execute the plan step by step
6. Review the outputs
7. Improve weak areas
8. Deliver the final result

**Please review this plan and let me know if you'd like any modifications before we proceed with implementation.**


---

## APPENDIX: Save Function Architecture (Updated)

### SaveContext Design

Based on user feedback, we've enhanced the save function system with a clean **SaveContext** object:

**Note:** This appendix uses the consolidated configuration schema
(`menu_id`, `title_key`, `layout`, `translation_key`, `action`, `value`),
which supersedes Phase 1's `heading_id` / `pattern` / `text_id` /
`show_para` keys. Consolidate on this schema during implementation and keep
the Phase 1 keys only as input aliases. `SaveContext` itself lives in
`models.py` so handlers, registry, and users can import it from one place.

```python
from dataclasses import dataclass
from typing import Optional, Any, Dict, Union, Callable, Awaitable
from telegram import Update
from telegram.ext import ContextTypes

@dataclass
class SaveContext:
    """
    Context object passed to all save functions.
    
    Provides all information needed for save operations:
    - Bot context (update, context)
    - Store for per-user data access (UserDataStore protocol, Phase 4)
    - Menu/button configuration
    - Parameter and value to save
    """
    update: Update
    context: ContextTypes.DEFAULT_TYPE
    store: 'UserDataStore'
    parameter: str
    value: Any
    button_config: 'ButtonConfig'
    menu_config: 'MenuConfig'
    additional_setup: Dict[str, Any]

# Type alias for save functions (supports both sync and async)
SaveFunc = Union[
    Callable[[SaveContext], None],
    Callable[[SaveContext], Awaitable[None]]
]
```

### Built-in Save Functions

```python
async def save_parameter(save_context: SaveContext) -> None:
    """Save a parameter value for the user."""
    data = {save_context.parameter: save_context.value}
    data.update(save_context.additional_setup)
    await save_context.store.save(
        save_context.update, save_context.context, data
    )

async def toggle_parameter(save_context: SaveContext) -> None:
    """Toggle a boolean parameter."""
    current = await save_context.store.get(
        save_context.update, save_context.context, save_context.parameter
    )
    new_value = not current if isinstance(current, bool) else (
        'no' if current == 'yes' else 'yes'
    )
    data = {save_context.parameter: new_value}
    data.update(save_context.additional_setup)
    await save_context.store.save(
        save_context.update, save_context.context, data
    )
```

### Custom Save Functions

Users can define any save function with the SaveContext parameter:

```python
# Example 1: Custom database save
async def save_to_mongodb(save_context: SaveContext) -> None:
    from myapp.database import get_db
    db = get_db()
    user_id = save_context.update.effective_user.id
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {
            save_context.parameter: save_context.value,
            **save_context.additional_setup
        }}
    )

# Example 2: Save with validation
async def save_with_validation(save_context: SaveContext) -> None:
    if not is_valid(save_context.parameter, save_context.value):
        # Could send error message to user
        return
    await save_parameter(save_context)

# Example 3: Sync function (also supported)
def save_to_json(save_context: SaveContext) -> None:
    import json
    user_id = save_context.update.effective_user.id
    filepath = f"data/user_{user_id}.json"
    data = {save_context.parameter: save_context.value}
    data.update(save_context.additional_setup)
    with open(filepath, "w") as f:
        json.dump(data, f)
```

### Save Function Registration

```python
class MenuRegistry:
    def __init__(self, store: Optional[UserDataStore] = None):
        self.store = store or ContextUserDataStore()
        self.save_functions: Dict[str, SaveFunc] = {
            'save_parameter': save_parameter,
            'toggle_parameter': toggle_parameter,
        }
    
    def register_save_function(self, name: str, func: SaveFunc) -> None:
        """Register a custom save function."""
        self.save_functions[name] = func
    
    def register_save_functions(self, funcs: Dict[str, SaveFunc]) -> None:
        """Register multiple save functions."""
        self.save_functions.update(funcs)
```

### Usage Example

```python
from telegram_menu import (MenuRegistry, MenuConfig, ButtonConfig,
                           ButtonAction, SaveContext)

# Define custom save function
async def my_custom_save(save_context: SaveContext) -> None:
    user_id = save_context.update.effective_user.id
    # Custom save logic here
    my_storage.save(user_id, save_context.parameter, save_context.value)

# Create and configure registry
registry = MenuRegistry()
registry.register_save_function('my_save', my_custom_save)

# Use in menu config
menus = {
    'time_extend': MenuConfig(
        menu_id='time_extend',
        title_key='heading_time_extend',
        parameter='time_extend',
        save_func='my_save',  # References registered function
        layout=[[ButtonConfig(
            translation_key='button_one_day',
            action=ButtonAction.SELECT,
            value=1
        )]]
    )
}
```

### Handler Integration

The menu item handler will:
1. Parse callback_data to extract action, value, parameter
2. Build SaveContext object
3. Look up save function by name
4. Call save function with SaveContext

```python
# In handlers.py
async def menu_item_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # ... parse callback_data ...
    
    if menu_config.save_func and action == ButtonAction.SELECT:
        save_func = registry.get_save_function(menu_config.save_func)
        save_context = SaveContext(
            update=update,
            context=context,
            store=registry.store,
            parameter=menu_config.parameter,
            value=value,
            button_config=button_config,
            menu_config=menu_config,
            additional_setup=menu_config.additional_setup
        )
        
        # Support both sync and async functions
        if asyncio.iscoroutinefunction(save_func):
            await save_func(save_context)
        else:
            save_func(save_context)
    
    # ... continue with menu display ...
```

### Summary of Changes

This architecture provides:
- ✅ **Flexibility**: Any save logic can be implemented
- ✅ **Type safety**: SaveContext provides all needed data
- ✅ **Reusability**: Built-in functions can be used or extended
- ✅ **Decoupling**: Save functions don't depend on bot implementation
- ✅ **Testability**: Easy to test save functions in isolation
- ✅ **Backward compatibility**: Can replicate current behavior exactly
- ✅ **Sync and async support**: Works with both
- ✅ **Return value support**: Can return values for validation feedback
- ✅ **Error handling**: Wrapper can catch and log exceptions

---

## APPENDIX B: Package Management with pyproject.toml and uv

### Why pyproject.toml and uv?

Based on your AGENTS.md requirements:
- Use `pyproject.toml` for project configuration (modern standard)
- Use `uv` for package management and for all executions (`uv run`)

**uv** is a modern Python package manager that is:
- Blazingly fast (written in Rust)
- Drop-in replacement for pip
- Supports both sync and async dependency resolution
- Works with pyproject.toml natively

### Project Structure with uv

```
telegram-menu/
├── src/
│   └── telegram_menu/
│       ├── __init__.py
│       ├── config.py
│       ├── models.py
│       ├── keyboard.py
│       ├── handlers.py
│       ├── registry.py
│       ├── storage.py
│       └── exceptions.py
├── tests/
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_keyboard.py
│   ├── test_handlers.py
│   └── test_integration.py
├── examples/
│   └── basic_usage.py
├── pyproject.toml
├── README.md
├── AGENTS.md
└── .gitignore
```

### Complete pyproject.toml Configuration

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "telegram-menu"
version = "0.1.0"
description = "A Python package for creating complex button menus for Telegram chat bots"
readme = "README.md"
license = {text = "MIT"}
requires-python = ">=3.9"
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]
keywords = [
    "telegram",
    "bot",
    "menu",
    "inline-keyboard",
    "python-telegram-bot"
]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Software Development :: Libraries :: Python Modules",
]
dependencies = [
    "python-telegram-bot>=20.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "pytest-cov>=4.0",
    "black>=24.0",
    "ruff>=0.3",
    "mypy>=1.8",
]

[project.urls]
Homepage = "https://github.com/yourusername/telegram-menu"
Documentation = "https://github.com/yourusername/telegram-menu#readme"
Repository = "https://github.com/yourusername/telegram-menu.git"
Issues = "https://github.com/yourusername/telegram-menu/issues"

[tool.setuptools]
packages = ["telegram_menu"]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]

# ============================================================================
# Development Tools Configuration
# ============================================================================

[tool.black]
line-length = 88
target-version = ["py39", "py310", "py311", "py312"]
include = '\.pyi?$'
exclude = '''
/(
    \.git
    | \.venv
    | build
    | dist
    | __pycache__
)/
'''

[tool.ruff]
line-length = 88
target-version = "py39"
select = [
    "E",   # pycodestyle errors
    "F",   # pyflakes
    "I",   # isort
    "N",   # pep8-naming
    "W",   # pycodestyle warnings
    "UP",  # pyupgrade
    "B",   # flake8-bugbear
    "C4",  # flake8-comprehensions
    "SIM", # flake8-simplify
]
ignore = [
    "E501",  # line too long (handled by black)
    "N803",  # argument name should be lowercase
    "N806",  # variable name should be lowercase
]
fixable = ["ALL"]
unfixable = []

[tool.ruff.isort]
known-first-party = ["telegram_menu"]

[tool.mypy]
python_version = "3.9"
warn_return_any = true
warn_unused_configs = true
ignore_missing_imports = true
warn_redundant_casts = true
warn_unused_ignores = true

# ============================================================================
# uv Configuration (Optional)
# ============================================================================
# uv will automatically use pyproject.toml
# You can add uv-specific settings in .toml files or use uv commands

[tool.uv]
# Optional: Pin specific versions for reproducibility
# dev-dependencies = [
#     "pytest>=7.0",
#     "pytest-asyncio>=0.21",
# ]

# ============================================================================
# pytest Configuration
# ============================================================================

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
python_functions = ["test_*"]
python_classes = ["Test*"]
addopts = "-v --tb=short"

# ============================================================================
# Coverage Configuration
# ============================================================================

[tool.coverage.run]
source = ["src/telegram_menu"]
branch = true

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]

# ============================================================================
# Documentation Configuration
# ============================================================================

[tool.pdoc]
module = "telegram_menu"
output_directory = "docs"
html = true
open = false

---

## APPENDIX C: Improved Language Translation System

### Current Approach Analysis

Your current `language.py` uses a flat dictionary structure:
```python
lang_dict = {
    'button_language': {'DE': 'Sprache', 'EN': 'Language', 'FR': 'Langue'},
    'button_ger': {'DE': 'Deutsch', 'EN': 'German', 'FR': 'Allmand'},
}
```

**Strengths:**
- Simple and straightforward
- Easy to understand
- Works well for small projects

**Limitations:**
- All translations in one large file
- Hard to add new languages without editing code
- No support for pluralization
- No support for context-specific translations
- Translators need to edit Python files

### Recommended Improvement: Translation Manager with File-Based Translations

#### Option 1: JSON File-Based Translations (Recommended)

**Structure:**
```
translations/
├── en.json
├── de.json
├── fr.json
└── ...
```

**en.json:**
```json
{
  "button_language": "Language",
  "button_ger": "German",
  "button_eng": "English",
  "heading_main": "Settings:",
  "heading_time_extend": "How far should the forecast look ahead?"
}
```

**de.json:**
```json
{
  "button_language": "Sprache",
  "button_ger": "Deutsch",
  "button_eng": "Englisch",
  "heading_main": "Einstellungen:",
  "heading_time_extend": "Wie weit soll die Vorhersage in die Zukunft reichen?"
}
```

**Implementation:**
```python
# config.py
from typing import Dict, Optional
from pathlib import Path
import json


class TranslationManager:
    """
    Manages translations loaded from JSON files.
    
    Features:
    - Load translations from JSON files
    - Fallback to default language
    - Support for multiple translation directories
    - Caching for performance
    """
    
    def __init__(
        self,
        translations_dir: str = "translations",
        default_language: str = "en"
    ):
        self.translations_dir = Path(translations_dir)
        self.default_language = default_language
        self._translations: Dict[str, Dict[str, str]] = {}
        self._loaded = False
    
    def load(self) -> None:
        """Load all translation files."""
        if self._loaded:
            return
        
        for lang_file in self.translations_dir.glob("*.json"):
            lang_code = lang_file.stem
            try:
                with open(lang_file, 'r', encoding='utf-8') as f:
                    self._translations[lang_code] = json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                # Log error but continue
                import warnings
                warnings.warn(f"Failed to load translations for {lang_code}: {e}")
        
        self._loaded = True
    
    def get(self, key: str, lang: str, default: Optional[str] = None) -> str:
        """
        Get a translation for a given key and language.
        
        Args:
            key: The translation key (e.g., 'button_language')
            lang: Language code (e.g., 'de', 'en', 'fr')
            default: Fallback text if key not found
            
        Returns:
            The translated text, or default if not found
        """
        if not self._loaded:
            self.load()
        
        # Try the requested language
        if lang in self._translations:
            translation = self._translations[lang].get(key)
            if translation:
                return translation
        
        # Fallback to default language
        if self.default_language in self._translations:
            translation = self._translations[self.default_language].get(key)
            if translation:
                return translation
        
        # Final fallback
        return default or key
    
    def get_or_key(self, key: str, lang: str) -> str:
        """Get translation or return the key itself."""
        return self.get(key, lang, default=key)
    
    def add_translation(self, lang: str, key: str, text: str) -> None:
        """Add a translation at runtime."""
        if lang not in self._translations:
            self._translations[lang] = {}
        self._translations[lang][key] = text
    
    def get_languages(self) -> list:
        """Get list of loaded languages."""
        return list(self._translations.keys())
```

**Usage in Menu System:**
```python
# Initialize translation manager
translations = TranslationManager(
    translations_dir="my_app/translations",
    default_language="en"
)

# In menu config or button config, use translation keys
menu = MenuConfig(
    menu_id='main',
    title_key='heading_main',  # Will be translated
    layout=[[ButtonConfig(
        translation_key='button_language',  # Will be translated
        action=ButtonAction.NAVIGATE,
        target_menu='language'
    )]]
)

# In keyboard generator:
def generate_button_text(button: ButtonConfig, language: str) -> str:
    if button.text:
        return button.text
    if button.translation_key:
        return translations.get(button.translation_key, language)
    return ""
```

#### Option 2: Hybrid Approach (Dict + Files)

Support both inline dictionaries and file-based translations:

```python
class TranslationManager:
    def __init__(
        self,
        translations_dir: Optional[str] = None,
        inline_translations: Optional[Dict[str, Dict[str, str]]] = None,
        default_language: str = "en"
    ):
        self.translations_dir = translations_dir
        self.inline_translations = inline_translations or {}
        self.default_language = default_language
        self._file_translations: Dict[str, Dict[str, str]] = {}
    
    def load(self) -> None:
        """Load translations from files if directory is specified."""
        if self.translations_dir:
            # Load from files as in Option 1
            pass
    
    def get(self, key: str, lang: str, default: Optional[str] = None) -> str:
        """
        Get translation, checking file translations first, then inline.
        """
        # Try file translations
        if lang in self._file_translations:
            if key in self._file_translations[lang]:
                return self._file_translations[lang][key]
        
        # Try inline translations
        if lang in self.inline_translations:
            if key in self.inline_translations[lang]:
                return self.inline_translations[lang][key]
        
        # Fallback to default language
        if self.default_language in self._file_translations:
            if key in self._file_translations[self.default_language]:
                return self._file_translations[self.default_language][key]
        
        if self.default_language in self.inline_translations:
            if key in self.inline_translations[self.default_language]:
                return self.inline_translations[self.default_language][key]
        
        return default or key
```

**Usage:**
```python
# For backward compatibility with your existing lang_dict
translations = TranslationManager(
    inline_translations=lang_dict,  # Your existing dict
    default_language="en"
)

# Or use files
translations = TranslationManager(
    translations_dir="translations",
    default_language="en"
)

# Or both
translations = TranslationManager(
    translations_dir="translations",
    inline_translations=lang_dict,
    default_language="en"
)
```

#### Option 3: Language Resolution Hook

The menu system resolves the language in `MenuHandlerFactory.resolve_language`
(Phase 3): custom `language_getter` hook first, then
`context.user_data['language']` (set automatically when the user picks a
language through a menu), then the Telegram client language, then the
configured default. Users with a database-backed language table only supply
the hook, no subclass:

```python
def my_language_getter(update, context) -> str:
    return my_db.get_language(update.effective_user.id)

registry = MenuRegistry(language_getter=my_language_getter)
```

### Comparison of Options

| Feature | Current Dict | JSON Files | Hybrid | Gettext |
|---------|--------------|------------|--------|---------|
| Easy for translators | ❌ | ✅ | ✅ | ✅ |
| No code changes | ❌ | ✅ | ✅ | ⚠️ |
| Pluralization support | ❌ | ❌ | ❌ | ✅ |
| Context support | ❌ | ❌ | ❌ | ✅ |
| Multiple formats | ❌ | ✅ | ✅ | ❌ |
| Backward compatible | ✅ | ❌ | ✅ | ❌ |
| Runtime additions | ❌ | ❌ | ✅ | ❌ |
| Loading performance | ✅ | ⚠️ | ⚠️ | ⚠️ |

**Recommendation:** **Hybrid Approach (Option 2)**

- Maintains backward compatibility with your existing `lang_dict`
- Supports file-based translations for easier editing
- Allows runtime additions
- Simple to implement and understand

### File-Based Translation Workflow

1. **Create translation directory:**
   ```bash
   mkdir -p translations
   ```

2. **Create translation files:**
   ```bash
   # English (default)
   echo '{"button_language": "Language"}' > translations/en.json
   
   # German
   echo '{"button_language": "Sprache"}' > translations/de.json
   
   # French
   echo '{"button_language": "Langue"}' > translations/fr.json
   ```

3. **Initialize TranslationManager:**
   ```python
   from telegram_menu import TranslationManager
   
   translations = TranslationManager(
       translations_dir="translations",
       default_language="en"
   )
   ```

4. **Use in menu system:**
   ```python
   from telegram_menu import MenuConfig, ButtonConfig, MenuRegistry
   
   registry = MenuRegistry(translation_manager=translations)
   ```

### Advanced Features (Optional)

#### 1. String Formatting

Support for formatted strings with variables:

```python
# In translation file:
{
  "welcome_message": "Welcome {name} to {app_name}!"
}

# Usage:
translation = translations.get("welcome_message", "en")
formatted = translation.format(name="John", app_name="Telegram Menu")
```

#### 2. Pluralization (Simple)

```python
# In translation file:
{
  "item_count": {
    "one": "{count} item",
    "other": "{count} items"
  }
}

# In TranslationManager:
def get_plural(self, key: str, lang: str, count: int, **kwargs) -> str:
    translations = self._translations.get(lang, {}).get(key, {})
    if isinstance(translations, dict):
        plural_key = "one" if count == 1 else "other"
        template = translations.get(plural_key, translations.get("other", ""))
        return template.format(count=count, **kwargs)
    return self.get(key, lang, **kwargs)

# Usage:
translation = translations.get_plural("item_count", "en", count=5)
# Returns: "5 items"
```

#### 3. Translation Context

```python
# In translation file:
{
  "button": {
    "short": "Btn",
    "long": "Button"
  }
}

# Usage:
translation = translations.get("button.long", "en")
```

### Summary

**For your project, I recommend the Hybrid Approach (Option 2)** because:

1. ✅ **Backward compatible** - Works with your existing `lang_dict`
2. ✅ **File-based support** - Can load from JSON files for easier editing
3. ✅ **Flexible** - Can use inline, files, or both
4. ✅ **Simple** - Easy to implement and understand
5. ✅ **Extensible** - Can add features like formatting and pluralization later

This gives you the best of both worlds: your existing code continues to work, but you have the option to move to file-based translations in the future.

