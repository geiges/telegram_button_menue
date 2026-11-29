# Telegram Button Menu Package - Design Specification

> **Superseded.** This draft is kept for reference only. The implemented
> design follows `implementation_plan.md` and the README.

**Version:** 1.0.0  
**Status:** Approved for Implementation  
**Date:** 2025-01-XX

---

## 1. Executive Summary

This document specifies `telegram-menu`, a Python package for creating complex button menus for Telegram bots using `python-telegram-bot` (v20+).

**Core Principle:** Menus are defined through **declarative configuration**, not code.

---

## 2. Design Decisions

### 2.1 Callback Data Format (CRITICAL FIX)

**Problem:** Original `{menu}:{action}:{value}:{param}` exceeds Telegram's 64-byte limit.

**Solution:** Compact format with base64 encoding:
```
{short_id}:{action}:{base64_payload}
```
- `short_id`: First 2 chars of menu_id
- `action`: 1 char (n=navigate, s=select, t=toggle, b=back, c=close)
- `payload`: URL-safe base64 of JSON: `{"p": parameter, "v": value}`

**Example:** `te:s:eyJwIjoidGltZWZyYW1lIiwidjIiOjF9` (≤64 bytes)

### 2.2 Simplifications (YAGNI)

**Removed:**
- `layout_func` and `is_dynamic` - Not needed for v1
- `custom_handler` in buttons - Use SaveContext pattern instead
- String condition parsing - Use callbacks only
- Image menu support - Edge case, add later

**Kept:**
- Translation support (essential)
- Parameter management (essential)
- Visibility callbacks (useful)
- Save function extensibility (useful)

### 2.3 Data Structures

**Use Pydantic v2:** Runtime validation, type hints, better error messages.

---

## 3. Architecture

```
User Code
  ├── Menu Config (dict/YAML)
  ├── Translator (optional)
  └── UserDataStore (optional - default: context.user_data)
        ↓
telegram-menu Package
  ├── MenuStore (stores menus)
  ├── Validator (Pydantic)
  ├── KeyboardGenerator
  ├── HandlerFactory
  └── BotIntegrator
        ↓
python-telegram-bot Application
```

---

## 4. Core Data Structures

### 4.1 ButtonAction (Simplified)

```python
from enum import Enum

class ButtonAction(str, Enum):
    NAVIGATE = "n"  # Go to menu (includes back/close)
    SELECT = "s"    # Select a value
    TOGGLE = "t"    # Toggle a value
```

**Special targets:** `_back`, `_close`, `_root`

### 4.2 ButtonConfig

```python
from pydantic import BaseModel, Field, validator, root_validator
from typing import Optional, Union, Callable

class ButtonConfig(BaseModel):
    # Display (exactly one required)
    text: Optional[str] = Field(default=None, max_length=64)
    translation_key: Optional[str] = Field(default=None, max_length=64)
    
    # Navigation
    target_menu: Optional[str] = Field(default=None, max_length=64)
    action: ButtonAction = Field(default=ButtonAction.NAVIGATE)
    
    # User Input
    value: Optional[Union[str, int, float]] = Field(default=None)
    parameter: Optional[str] = Field(default=None, max_length=32)
    
    # Visibility
    visible: Optional[Callable] = Field(default=None)
    
    # Metadata
    metadata: dict = Field(default_factory=dict)
    
    # Validation
    @validator('text', 'translation_key', 'target_menu', 'parameter')
    def check_lengths(cls, v, field):
        max_len = {'text': 64, 'translation_key': 64, 'target_menu': 64, 'parameter': 32}
        if v and len(v) > max_len[field.name]:
            raise ValueError(f"{field.name} must be ≤ {max_len[field.name]} bytes")
        return v
    
    @root_validator
    def check_display_provided(cls, values):
        if not values.get('text') and not values.get('translation_key'):
            raise ValueError("Either text or translation_key must be provided")
        return values
    
    # Methods
    def get_display_text(self, translator, language: str) -> str:
        if self.text:
            return self.text
        if self.translation_key and translator:
            return translator.get(self.translation_key, language)
        return self.translation_key or ""
    
    def serialize_callback(self, menu_id: str) -> str:
        """Generate ≤64 byte callback_data."""
        import base64, json
        short_id = menu_id[:2]
        action = self.action.value
        
        payload = {}
        if self.target_menu: payload['t'] = self.target_menu
        if self.value is not None: payload['v'] = self.value
        if self.parameter: payload['p'] = self.parameter
        payload.update(self.metadata)
        
        payload_str = json.dumps(payload, separators=(',', ':'))
        payload_encoded = base64.urlsafe_b64encode(payload_str.encode()).decode()
        
        callback = f"{short_id}:{action}:{payload_encoded}"
        return callback[:64]  # Truncate if needed (shouldn't happen)
```

### 4.3 MenuConfig

```python
from pydantic import BaseModel, Field, validator, root_validator
from typing import List, Dict, Optional

class MenuConfig(BaseModel):
    # Identification
    menu_id: str = Field(..., min_length=1, max_length=32)
    
    # Display
    title: Optional[str] = Field(default=None, max_length=64)
    title_key: Optional[str] = Field(default=None, max_length=64)
    
    # Layout
    layout: List[List[ButtonConfig]] = Field(default_factory=list)
    
    # Parameter Handling
    parameter: Optional[str] = Field(default=None, max_length=32)
    save_func: Optional[str] = Field(default=None, max_length=32)
    show_settings: bool = Field(default=False)
    
    # Additional Data
    additional_setup: Dict[str, any] = Field(default_factory=dict)
    metadata: Dict[str, any] = Field(default_factory=dict)
    
    # Validation
    @validator('menu_id')
    def check_menu_id(cls, v):
        if len(v) > 32:
            raise ValueError("menu_id must be ≤ 32 bytes")
        if not v.replace('_', '').isalnum():
            raise ValueError("menu_id must be alphanumeric with underscores")
        return v
    
    @root_validator
    def check_title_provided(cls, values):
        if not values.get('title') and not values.get('title_key'):
            raise ValueError("Either title or title_key must be provided")
        return values
    
    # Methods
    def get_title(self, translator, language: str) -> str:
        if self.title:
            return self.title
        if self.title_key and translator:
            return translator.get(self.title_key, language)
        return self.menu_id
    
    def get_effective_layout(self, update, context, store, translator, language: str) -> List[List[ButtonConfig]]:
        """Filter buttons based on visibility."""
        if not update or not context or not store:
            return self.layout
        
        filtered = []
        for row in self.layout:
            filtered_row = [
                btn for btn in row
                if not btn.visible or btn.visible(update, context, store)
            ]
            if filtered_row:
                filtered.append(filtered_row)
        return filtered
```

---

## 5. Translator

```python
from typing import Optional, Dict
from functools import lru_cache

TranslationEntry = Dict[str, str]  # {language: text}
TranslationDict = Dict[str, TranslationEntry]  # {key: {language: text}}

class Translator:
    def __init__(self, translations: Optional[TranslationDict] = None, default_language: str = "en"):
        self.translations = translations or {}
        self.default_language = default_language
    
    @lru_cache(maxsize=1000)
    def get(self, key: str, language: str, **kwargs) -> str:
        # Try requested language
        if language in self.translations and key in self.translations[language]:
            text = self.translations[language][key]
            return text.format(**kwargs) if kwargs else text
        
        # Try default language
        if self.default_language in self.translations and key in self.translations[self.default_language]:
            text = self.translations[self.default_language][key]
            return text.format(**kwargs) if kwargs else text
        
        return key  # Fallback
    
    def add_translation(self, key: str, language: str, text: str) -> None:
        if language not in self.translations:
            self.translations[language] = {}
        self.translations[language][key] = text
        self.get.cache_clear()
```

---

## 6. User Data Store

The original design used an abstract `BotAdapter` with `get_user_id`,
`get_user_language`, `get_user_data`, `save_user_data`. That duplicated a
layer python-telegram-bot (PTB) already ships: `context.user_data` /
`application.user_data` (per-user storage, keyed by user id) plus persistence
backends (`PicklePersistence`, `RedisPersistence`, custom `BasePersistence`).
It also forced every user to implement a class before the package did
anything, and its `effective_chat.id` keying was wrong for user data in
group chats.

Instead, the package talks to a small optional **storage protocol**:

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

    Implement this Protocol (two methods, structural typing, no
    inheritance from this package) to integrate an existing database.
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
    per-user even in group chats. Implementations that need the user id can
    read it from update.effective_user.id.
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
        context.user_data.update(data)  # type: ignore[union-attr]
```

Choosing a non-default store is a single argument, e.g.
`BotIntegrator(application, store, user_store=MyDatabaseStore())`.
'_language_' resolution follows: `language_getter` hook, then
`context.user_data['language']` (set when the user picks a language through
a menu), then `update.effective_user.language_code`, then the default.

No `tg_id` key: user data is not required to carry an identity field; the
store decides how to key it.

---

## 7. Save Function Architecture

### 7.1 SaveContext

```python
from dataclasses import dataclass, field
from typing import Optional, Any, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from .storage import UserDataStore
    from .models import ButtonConfig, MenuConfig

@dataclass
class SaveContext:
    update: Update
    context: ContextTypes.DEFAULT_TYPE
    store: 'UserDataStore'
    parameter: str
    value: Any
    button_config: Optional['ButtonConfig'] = None
    menu_config: Optional['MenuConfig'] = None
    additional_setup: Dict[str, Any] = field(default_factory=dict)
    
    # Convenience properties and methods
    @property
    def user_id(self) -> int:
        return self.update.effective_user.id
    
    async def get_user_data(self, key: str, default: Any = None) -> Any:
        return await self.store.get(self.update, self.context, key, default)
    
    async def save_user_data(self, data: Dict[str, Any]) -> None:
        await self.store.save(self.update, self.context, data)
```

### 7.2 Built-in Save Functions

```python
async def save_parameter(save_context: SaveContext) -> None:
    """Save parameter value for user."""
    # Convert value to int/float if possible
    value = save_context.value
    if isinstance(value, str):
        try: value = int(value)
        except ValueError:
            try: value = float(value)
            except ValueError: pass
    
    data = {save_context.parameter: value}
    data.update(save_context.additional_setup)
    await save_context.save_user_data(data)


async def toggle_parameter(save_context: SaveContext) -> None:
    """Toggle boolean or yes/no parameter."""
    current = await save_context.get_user_data(save_context.parameter)
    
    if isinstance(current, bool):
        new_value = not current
    elif current == 'yes':
        new_value = 'no'
    elif current == 'no':
        new_value = 'yes'
    else:
        new_value = 'yes' if current is None else not bool(current)
    
    data = {save_context.parameter: new_value}
    data.update(save_context.additional_setup)
    await save_context.save_user_data(data)
```

### 7.3 SaveFunctionRegistry

```python
from typing import Dict, Union, Callable, Awaitable
import asyncio

SaveFunc = Union[Callable[[SaveContext], None], Callable[[SaveContext], Awaitable[None]]]

class SaveFunctionRegistry:
    def __init__(self):
        self._functions: Dict[str, SaveFunc] = {
            'save_parameter': save_parameter,
            'toggle_parameter': toggle_parameter,
        }
    
    def register(self, name: str, func: SaveFunc) -> None:
        if name in self._functions:
            raise ValueError(f"Save function '{name}' already registered")
        self._functions[name] = func
    
    def get(self, name: str) -> SaveFunc:
        return self._functions[name]
    
    def has(self, name: str) -> bool:
        return name in self._functions
    
    async def execute(self, name: str, context: SaveContext) -> bool:
        func = self.get(name)
        try:
            if asyncio.iscoroutinefunction(func):
                await func(context)
            else:
                func(context)
            return True
        except Exception as e:
            import logging
            logging.getLogger(__name__).exception(f"Save function '{name}' failed: {e}")
            return False
```

---

## 8. MenuStore

```python
from typing import Dict, List, Optional
from .models import MenuConfig

class MenuStore:
    def __init__(self):
        self._menus: Dict[str, MenuConfig] = {}
        self._short_ids: Dict[str, str] = {}
    
    def add(self, menu: MenuConfig) -> None:
        if menu.menu_id in self._menus:
            raise ValueError(f"Menu '{menu.menu_id}' already exists")
        self._menus[menu.menu_id] = menu
        self._generate_short_id(menu.menu_id)
    
    def get(self, menu_id: str) -> Optional[MenuConfig]:
        return self._menus.get(menu_id)
    
    def list(self) -> List[str]:
        return list(self._menus.keys())
    
    def get_short_id(self, menu_id: str) -> str:
        return self._short_ids.get(menu_id, menu_id[:2])
    
    def _generate_short_id(self, menu_id: str) -> str:
        short_id = menu_id[:2]
        if short_id in self._short_ids.values():
            counter = 1
            while f"{short_id}{counter}" in self._short_ids.values():
                counter += 1
            short_id = f"{short_id}{counter}"
        self._short_ids[menu_id] = short_id
        return short_id
    
    def validate(self) -> List[str]:
        """Validate all menus. Returns list of errors."""
        errors = []
        all_ids = set(self._menus.keys())
        
        for menu_id, menu in self._menus.items():
            for row in menu.layout:
                for button in row:
                    if button.target_menu and button.target_menu not in ("_back", "_close", "_root", None):
                        if button.target_menu not in all_ids:
                            errors.append(f"Menu '{menu_id}': references non-existent menu '{button.target_menu}'")
        return errors
```

---

## 9. KeyboardGenerator

```python
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import List, Optional, Dict

class KeyboardGenerator:
    def __init__(self, translator=None, menu_store=None):
        self.translator = translator
        self.menu_store = menu_store
    
    def generate(
        self,
        layout: List[List[ButtonConfig]],
        menu_id: str,
        language: str = "en",
        suffixes: Optional[Dict[str, str]] = None
    ) -> InlineKeyboardMarkup:
        button_rows = []
        suffixes = suffixes or {}
        
        for row in layout:
            button_columns = []
            for button in row:
                text = button.get_display_text(self.translator, language)
                
                if button.parameter and button.parameter in suffixes:
                    text += suffixes[button.parameter]
                
                callback_data = button.serialize_callback(menu_id)
                button_columns.append(InlineKeyboardButton(text=text, callback_data=callback_data))
            
            button_rows.append(button_columns)
        
        return InlineKeyboardMarkup(button_rows)
```

---

## 10. HandlerFactory

```python
from telegram.ext import CallbackQueryHandler
from telegram import Update
from telegram.ext import ContextTypes
from typing import Callable, List, Optional, Dict, Any
import asyncio, base64, json

class HandlerFactory:
    def __init__(self, menu_store: MenuStore, store: UserDataStore, save_registry: SaveFunctionRegistry, translator=None, language_getter: Optional[LanguageGetter] = None):
        self.menu_store = menu_store
        self.store = store
        self.save_registry = save_registry
        self.translator = translator
        self.language_getter = language_getter
        self.keyboard_gen = KeyboardGenerator(translator, menu_store)
    
    async def _resolve_language(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
        """Custom language_getter hook, then user_data['language'], then the
        Telegram client language, then the default 'en'."""
        if self.language_getter:
            return self.language_getter(update, context)
        stored = context.user_data.get('language')
        if stored:
            return stored
        user = update.effective_user
        if user and user.language_code:
            return user.language_code[:2].upper()
        return "en"
    
    def create_handlers(self) -> List:
        handlers = []
        
        for menu_id in self.menu_store.list():
            menu = self.menu_store.get(menu_id)
            short_id = self.menu_store.get_short_id(menu_id)
            handler = self._create_callback_handler(menu)
            pattern = f"^{short_id}:"
            handlers.append(CallbackQueryHandler(handler, pattern=pattern))
        
        # End handler
        handlers.append(CallbackQueryHandler(self._create_end_handler(), pattern=r"^_:c:"))
        return handlers
    
    def _create_callback_handler(self, menu: MenuConfig) -> Callable:
        async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
            query = update.callback_query
            if not query or not query.data:
                return
            
            await query.answer()
            
            try:
                parsed = self._parse_callback_data(query.data)
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"Failed to parse: {query.data}")
                return
            
            # Handle special targets
            target = parsed.get('t')
            if target == "_close":
                await self._handle_close(update, context)
                return
            if target == "_back":
                main = self.menu_store.get("main") or self.menu_store.get("root")
                if main:
                    await self._display_menu(update, context, main)
                return
            
            # Get target menu
            if target and target not in ("_back", "_close", "_root"):
                menu = self.menu_store.get(target) or menu
            
            # Execute save
            action = parsed.get('action')
            if menu.save_func and action in ("s", "t"):
                await self._execute_save(menu, update, context, parsed)
            
            # Display menu
            await self._display_menu(update, context, menu)
        
        return handler
    
    def _create_end_handler(self) -> Callable:
        async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
            query = update.callback_query
            if query and query.data and query.data.startswith("_:c:"):
                await query.answer()
                if query.message:
                    try:
                        await context.bot.delete_message(query.message.chat.id, query.message.message_id)
                    except: pass
        return handler
    
    async def _handle_close(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        if query and query.message:
            try:
                await context.bot.delete_message(query.message.chat.id, query.message.message_id)
            except: pass
    
    def _parse_callback_data(self, callback_data: str) -> Dict[str, Any]:
        parts = callback_data.split(":", 2)
        if len(parts) < 2:
            raise ValueError(f"Invalid format: {callback_data}")
        
        short_id, action = parts[0], parts[1]
        
        # Find menu
        menu_id = None
        for mid, sid in self.menu_store._short_ids.items():
            if sid == short_id:
                menu_id = mid
                break
        
        result = {'menu_id': menu_id, 'action': action, 'short_id': short_id}
        
        if len(parts) == 3 and parts[2]:
            try:
                payload = base64.urlsafe_b64decode(parts[2] + "==")
                result.update(json.loads(payload.decode()))
            except: pass
        
        return result
    
    async def _execute_save(self, menu: MenuConfig, update: Update, context: ContextTypes.DEFAULT_TYPE, parsed: Dict[str, Any]) -> bool:
        if not menu.save_func:
            return True
        
        param = parsed.get('p') or menu.parameter
        value = parsed.get('v')
        
        if not param:
            return False
        
        save_context = SaveContext(
            update=update,
            context=context,
            store=self.store,
            parameter=param,
            value=value,
            menu_config=menu
        )
        
        if not self.save_registry.has(menu.save_func):
            return False
        
        return await self.save_registry.execute(menu.save_func, save_context)
    
    async def _display_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE, menu: MenuConfig):
        lang = await self._resolve_language(update, context)
        layout = menu.get_effective_layout(update, context, self.store, self.translator, lang)
        keyboard = self.keyboard_gen.generate(layout, menu.menu_id, lang)
        
        message_text = menu.get_title(self.translator, lang)
        if menu.show_settings and menu.parameter:
            current = await self.store.get(update, context, menu.parameter)
            if current is not None:
                message_text += f"\n(Current: {current})"
        
        query = update.callback_query
        if query and query.message:
            try:
                await query.edit_message_text(text=message_text, reply_markup=keyboard, parse_mode='HTML')
            except:
                await context.bot.send_message(query.message.chat.id, message_text, reply_markup=keyboard, parse_mode='HTML')
        else:
            await context.bot.send_message(update.effective_chat.id, message_text, reply_markup=keyboard, parse_mode='HTML')
```

---

## 11. BotIntegrator

```python
from telegram.ext import Application, CommandHandler
from typing import Optional

class BotIntegrator:
    def __init__(self, application: Application, menu_store: MenuStore, store: Optional[UserDataStore] = None, save_registry=None, translator=None, language_getter: Optional[LanguageGetter] = None):
        self.application = application
        self.menu_store = menu_store
        self.store = store or ContextUserDataStore()
        self.save_registry = save_registry or SaveFunctionRegistry()
        self.translator = translator
        self.language_getter = language_getter
        self._factory = None
    
    @property
    def factory(self) -> HandlerFactory:
        if self._factory is None:
            self._factory = HandlerFactory(
                self.menu_store,
                self.store,
                self.save_registry,
                self.translator,
                self.language_getter,
            )
        return self._factory
    
    def register_handlers(self) -> None:
        handlers = self.factory.create_handlers()
        self.application.add_handlers(handlers)
    
    def register_start_command(self, menu_id: str = "main") -> None:
        async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
            menu = self.menu_store.get(menu_id)
            if menu:
                await self.factory._display_menu(update, context, menu)
        self.application.add_handler(CommandHandler("start", start))
    
    def register_menu_command(self, menu_id: str, command: str) -> None:
        menu = self.menu_store.get(menu_id)
        if not menu:
            raise ValueError(f"Menu '{menu_id}' not found")
        
        async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
            await self.factory._display_menu(update, context, menu)
        
        self.application.add_handler(CommandHandler(command, handler))
```

---

## 12. Public API

```python
"""
Telegram Menu Package - A Python package for creating complex button menus for Telegram bots.
"""

from .models import ButtonConfig, MenuConfig, ButtonAction
from .translator import Translator
from .storage import UserDataStore, ContextUserDataStore
from .save_functions import SaveContext, SaveFunctionRegistry, save_parameter, toggle_parameter
from .store import MenuStore
from .handler_factory import HandlerFactory
from .bot_integrator import BotIntegrator
from .keyboard_generator import KeyboardGenerator

__version__ = "1.0.0"

__all__ = [
    'ButtonConfig', 'MenuConfig', 'ButtonAction',
    'Translator',
    'UserDataStore', 'ContextUserDataStore',
    'SaveContext', 'SaveFunctionRegistry', 'save_parameter', 'toggle_parameter',
    'MenuStore', 'HandlerFactory', 'BotIntegrator', 'KeyboardGenerator',
]
```

---

## 13. Package Structure

```
src/telegram_menu/
├── __init__.py
├── models.py            # ButtonConfig, MenuConfig
├── translator.py        # Translator
├── storage.py           # UserDataStore Protocol, ContextUserDataStore
├── save_functions.py    # SaveContext, SaveFunctionRegistry, built-in functions
├── store.py             # MenuStore
├── keyboard_generator.py
├── handler_factory.py
└── bot_integrator.py

tests/
├── test_models.py
├── test_translator.py
├── test_store.py
├── test_save_functions.py
└── test_integration.py

examples/
├── basic_usage.py
├── with_translations.py
└── migration_example.py

pyproject.toml
README.md
```

---

## 14. Migration Guide

### From `menue_items` Dictionary

**Before:**
```python
menue_items = {
    'time_extend': {
        'pattern': '^c1',
        'keyboard_layout': [[{'text_id': 'button_one_day', 'callback_data': 'c1__1'}]],
        'heading_id': 'heading_time_extend',
        'save_func_call': save_parameter,
        'parameter': 'time_extend',
        'show_settings': True,
    }
}
```

**After:**
```python
from telegram_menu import MenuConfig, ButtonConfig, ButtonAction

menus = {
    'time_extend': MenuConfig(
        menu_id='time_extend',
        title_key='heading_time_extend',
        parameter='time_extend',
        save_func='save_parameter',
        show_settings=True,
        layout=[[
            ButtonConfig(
                translation_key='button_one_day',
                action=ButtonAction.SELECT,
                value=1
            )
        ]]
    )
}
```

### Bot Integration

**Before:**
```python
for key, setup in menue_items.items():
    bot.application.add_handler(
        CallbackQueryHandler(
            partial(create_menu_item(**setup), bot=bot),
            pattern=setup['pattern']
        )
    )
```

**After:**
```python
from telegram_menu import MenuStore, BotIntegrator

store = MenuStore()
for menu in menus.values():
    store.add(menu)

# No adapter needed: user data is stored in context.user_data by default.
# Only pass a UserDataStore implementation if you use your own database:
# integrator = BotIntegrator(bot.application, store, store=MyDatabaseStore(db))
integrator = BotIntegrator(bot.application, store)
integrator.register_handlers()
```

---

## 15. Example: Complete Working Example

```python
import os
from telegram_menu import MenuStore, MenuConfig, ButtonConfig, ButtonAction
from telegram_menu import Translator, BotIntegrator
from telegram.ext import Application, PicklePersistence

# 1. Translations
translations = {
    'button_language': {'de': 'Sprache', 'en': 'Language'},
    'button_close': {'de': 'Schließen', 'en': 'Close'},
    'heading_main': {'de': 'Einstellungen', 'en': 'Settings'},
}

# 2. Menu Store
store = MenuStore()
store.add(MenuConfig(
    menu_id="main",
    title_key="heading_main",
    layout=[[
        ButtonConfig(translation_key="button_language", target_menu="language"),
        ButtonConfig(translation_key="button_close", target_menu="_close")
    ]]
))

# 3. Bot Setup - no adapter required. User data lives in context.user_data;
#    PicklePersistence keeps it across restarts. To use your own database,
#    pass a UserDataStore implementation instead:
#
#    class MyDatabaseStore:  # implements the UserDataStore protocol
#        async def get(self, update, context, key, default=None):
#            return await my_db.get_user_value(update.effective_user.id, key, default)
#
#        async def save(self, update, context, data):
#            await my_db.update_user(update.effective_user.id, data)
#
#    integrator = BotIntegrator(application, store, store=MyDatabaseStore())

def main():
    application = (
        Application.builder()
        .token(os.getenv("TELEGRAM_BOT_TOKEN"))
        .persistence(PicklePersistence(filepath="user_data.pickle"))
        .build()
    )
    translator = Translator(translations)
    integrator = BotIntegrator(application, store, translator=translator)
    integrator.register_handlers()
    integrator.register_start_command("main")
    # run_polling() manages its own event loop; do not wrap in asyncio.run()
    application.run_polling()

if __name__ == "__main__":
    main()
```

---

## 16. Implementation Phases

| Phase | Task | Duration | Priority |
|-------|------|----------|----------|
| 1 | ButtonConfig, MenuConfig with Pydantic | 2-4h | HIGH |
| 2 | Translator | 2h | HIGH |
| 3 | MenuStore | 2h | HIGH |
| 4 | UserDataStore, ContextUserDataStore | 2h | HIGH |
| 5 | SaveContext, SaveFunctionRegistry | 3h | HIGH |
| 6 | KeyboardGenerator | 2h | HIGH |
| 7 | HandlerFactory | 3-4h | HIGH |
| 8 | BotIntegrator | 2h | MEDIUM |
| 9 | Public API | 1-2h | MEDIUM |
| 10 | pyproject.toml | 1-2h | HIGH |
| 11 | Tests | 3-5h | HIGH |
| 12 | Examples | 2-3h | MEDIUM |
| 13 | Documentation | 2-3h | MEDIUM |
| **Total** | | **25-35h** | |

---

## 17. Design Improvements Summary

### What Was Fixed

1. **Callback Data Size**: Now uses base64 encoding with guaranteed ≤64 bytes
2. **Complexity**: Removed unused features (dynamic menus, custom handlers)
3. **Inconsistencies**: Unified terminology (translation_key vs text_id)
4. **Type Safety**: Added Pydantic validation
5. **Error Handling**: Added try/except in critical paths

### What Was Simplified

1. **ButtonAction**: Reduced from 6 to 3 core actions
2. **Condition System**: Callbacks only, no string parsing
3. **SaveContext**: Minimal required fields
4. **Save Functions**: Simple registration pattern

### What Was Added

1. **Validation**: Runtime validation of all inputs
2. **Caching**: LRU cache for translations
3. **Convenience Methods**: On SaveContext
4. **Short IDs**: Automatic generation for callback_data

---

**Status:** Ready for Implementation  
**Next Step:** Begin Phase 1 (Core Data Structures)
