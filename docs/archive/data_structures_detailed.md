# Detailed Data Structures Design - Telegram Menu Package

> **Superseded.** Kept for reference only. See `implementation_plan.md`.

## Based on Your Requirements

1. ✅ **Option 2: Explicit Fields** in ButtonConfig
2. ✅ **Dynamic menus and conditional navigation** (with reasonable effort)
3. ✅ **Separation of language translations** from menu structure
4. ✅ **Explicit menu_id field** (replaces regex patterns)

---

## 1. Translation System

Your current approach from `language.py`:
```python
lang_dict = {
    'button_language': {
        'DE': 'Sprache',
        'EN': 'Language',
        'FR': 'Langue'
    },
    # ...
}
```

**New Design:** Keep this exact structure, but make it a formal part of the package.

```python
from typing import Dict, TypedDict

# Type for a single translation entry
TranslationEntry = Dict[str, str]  # {lang_code: text}

# Type for the complete translation dictionary
TranslationDict = Dict[str, TranslationEntry]  # {key: {lang_code: text}}

# Example usage:
translations: TranslationDict = {
    'button_language': {'DE': 'Sprache', 'EN': 'Language', 'FR': 'Langue'},
    'heading_main': {'DE': 'Einstellungen:', 'EN': 'Settings:', 'FR': 'Paramètres:'},
    # ...
}
```

**Benefits:**
- ✅ Backward compatible with your existing `lang_dict`
- ✅ Clean separation from menu structure
- ✅ Can be loaded from JSON/YAML files
- ✅ Supports any number of languages

---

## 2. Button Configuration (ButtonConfig)

**Current approach:**
```python
{'text_id': 'button_one_day', 'callback_data': 'c1__1'}
```

**New Design:**

```python
from dataclasses import dataclass, field
from typing import Optional, Union, Callable, Any, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from telegram import Update
    from telegram.ext import ContextTypes
    from .adapters import BotAdapter


class ButtonAction(str, Enum):
    """Enum of supported button actions."""
    NAVIGATE = "navigate"      # Go to another menu
    SELECT = "select"          # Select a value for a parameter
    TOGGLE = "toggle"          # Toggle a boolean parameter
    BACK = "back"              # Go back to previous menu
    CUSTOM = "custom"          # Custom action (uses custom_handler)
    CLOSE = "close"            # Close the menu


@dataclass
class ButtonConfig:
    """
    Configuration for a single menu button.
    
    All fields are optional and have sensible defaults.
    Either `text` or `translation_key` must be provided.
    """
    
    # === Display ===
    # Direct text (takes precedence over translation_key if both provided)
    text: Optional[str] = None
    
    # Key to look up in translations dict
    translation_key: Optional[str] = None
    
    # === Navigation ===
    # Target menu to navigate to (required for navigate/back actions)
    target_menu: Optional[str] = None
    
    # Action type
    action: ButtonAction = ButtonAction.NAVIGATE
    
    # === User Input ===
    # Value to save/select (for SELECT/TOGGLE actions)
    value: Optional[Union[str, int, float]] = None
    
    # Which user parameter this affects (for SELECT/TOGGLE actions)
    parameter: Optional[str] = None
    
    # === Dynamic Behavior ===
    # Simple condition string for showing/hiding this button
    # Format: "user.{parameter} == {value}" or "user.is_admin"
    # Example: "user.language == 'EN'" or "user.timeframe == 'daily'"
    condition: Optional[str] = None
    
    # Custom condition function (takes update, context, adapter, returns bool)
    condition_func: Optional[Callable[[Any, Any, Any], bool]] = None
    
    # For CUSTOM actions: custom handler function
    custom_handler: Optional[Callable] = None
    
    # === Legacy Support ===
    # Manual callback_data override (for backward compatibility)
    # If provided, takes precedence over auto-generated callback_data
    callback_data: Optional[str] = None
    
    # === Metadata ===
    # Additional data to pass to save functions
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_display_text(self, translations: TranslationDict, language: str) -> str:
        """Get the display text for this button in the specified language."""
        if self.text:
            return self.text
        if self.translation_key and self.translation_key in translations:
            return translations[self.translation_key].get(language, self.translation_key)
        return self.translation_key or ""
    
    def serialize_callback(self) -> str:
        """
        Serialize button config to callback_data string.
        
        Format: {target_menu}:{action}:{value}:{parameter}
        
        This fits within Telegram's 64-byte limit for most cases.
        """
        if self.callback_data:
            return self.callback_data
        
        parts = []
        
        # Target menu (for routing)
        if self.target_menu:
            parts.append(self.target_menu)
        
        # Action
        parts.append(self.action.value)
        
        # Value (if present)
        if self.value is not None:
            parts.append(str(self.value))
        
        # Parameter (if present)
        if self.parameter:
            parts.append(self.parameter)
        
        return ":".join(parts)
```

### Button Examples

**Simple navigation:**
```python
ButtonConfig(
    translation_key='button_timeframe',
    target_menu='time_extend',
    action=ButtonAction.NAVIGATE
)
# callback_data: "time_extend:navigate"
```

**Select value:**
```python
ButtonConfig(
    translation_key='button_one_day',
    target_menu='time_extend',  # Stay in same menu after selection
    action=ButtonAction.SELECT,
    value=1,
    parameter='time_extend'
)
# callback_data: "time_extend:select:1:time_extend"
```

**Conditional button (only show for English users):**
```python
ButtonConfig(
    translation_key='admin_button',
    target_menu='admin_panel',
    action=ButtonAction.NAVIGATE,
    condition="user.language == 'EN'"
)
```

**Custom condition function:**
```python
async def is_admin(update, context, adapter):
    user_id = await adapter.get_user_id(update)
    return user_id in [123, 456]

ButtonConfig(
    translation_key='admin_button',
    target_menu='admin_panel',
    action=ButtonAction.NAVIGATE,
    condition_func=is_admin
)
```

**Back button:**
```python
ButtonConfig(
    translation_key='button_back',
    target_menu='main',
    action=ButtonAction.BACK
)
# callback_data: "main:back"
```

---

## 3. Menu Configuration (MenuConfig)

**Current approach:**
```python
'menue_items': {
    'main': {
        'pattern': 'main',
        'keyboard_layout': [[...]],
        'heading_id': 'heading_main',
        'save_func_call': save_parameter,
        'parameter': 'language',
        'show_settings': True,
        'additional_setup': {'key': 'value'}
    }
}
```

**New Design:**

```python
@dataclass
class MenuConfig:
    """
    Configuration for a complete menu.
    
    A menu consists of:
    - A title (optional)
    - A 2D layout of buttons
    - Parameter handling settings
    - Display options
    """
    
    # === Identification ===
    # Unique identifier for this menu (replaces 'pattern' from old code)
    menu_id: str
    
    # === Display ===
    # Direct title text
    title: Optional[str] = None
    
    # Title translation key
    title_key: Optional[str] = None
    
    # Optional image to display with menu
    image_path: Optional[str] = None
    
    # === Layout ===
    # 2D array of buttons (rows x columns)
    # Can be static or dynamic
    layout: list = field(default_factory=list)
    
    # === Parameter Handling ===
    # Default parameter name for this menu
    # If set, all SELECT/TOGGLE buttons without explicit parameter will use this
    parameter: Optional[str] = None
    
    # Name of save function to use (e.g., 'save_parameter', 'toggle_parameter')
    # Can be a string referencing a built-in function, or a custom callable
    save_func: Optional[Union[str, Callable]] = None
    
    # Whether to display current parameter value in menu
    show_settings: bool = False
    
    # Additional data to pass to save functions
    additional_setup: Dict[str, Any] = field(default_factory=dict)
    
    # === Dynamic Menu Support ===
    # If True, layout is generated dynamically
    is_dynamic: bool = False
    
    # Function to generate layout dynamically
    # Receives: update, context, adapter
    # Returns: List[List[ButtonConfig]]
    layout_func: Optional[Callable] = None
    
    # === Navigation ===
    # Default menu to return to (for BACK buttons without explicit target)
    parent_menu: Optional[str] = None
    
    # === Metadata ===
    # Additional metadata for this menu
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_title(self, translations: TranslationDict, language: str) -> str:
        """Get the title for this menu in the specified language."""
        if self.title:
            return self.title
        if self.title_key and self.title_key in translations:
            return translations[self.title_key].get(language, self.title_key)
        return self.menu_id
    
    def get_effective_layout(
        self,
        update: Optional[Any] = None,
        context: Optional[Any] = None,
        adapter: Optional[Any] = None,
        translations: Optional[TranslationDict] = None,
        language: str = "EN"
    ) -> list:
        """
        Get the layout, generating dynamically if needed.
        
        Also filters out buttons that don't meet their conditions.
        """
        if self.is_dynamic and self.layout_func:
            layout = self.layout_func(update, context, adapter)
        else:
            layout = self.layout
        
        # Filter buttons based on conditions
        return self._filter_buttons_by_conditions(layout, update, context, adapter)
    
    def _filter_buttons_by_conditions(
        self,
        layout: list,
        update: Any,
        context: Any,
        adapter: Any
    ) -> list:
        """Filter out buttons that don't meet their condition."""
        if not update or not adapter:
            return layout
        
        filtered_layout = []
        for row in layout:
            filtered_row = []
            for button in row:
                if self._button_meets_condition(button, update, context, adapter):
                    filtered_row.append(button)
            if filtered_row:  # Only add row if it has buttons
                filtered_layout.append(filtered_row)
        return filtered_layout
    
    def _button_meets_condition(
        self,
        button: ButtonConfig,
        update: Any,
        context: Any,
        adapter: Any
    ) -> bool:
        """Check if a button meets its display condition."""
        # No condition = always show
        if not button.condition and not button.condition_func:
            return True
        
        # Check condition function
        if button.condition_func:
            try:
                return button.condition_func(update, context, adapter)
            except Exception:
                return False
        
        # Check simple condition string
        if button.condition:
            return self._evaluate_condition_string(button.condition, update, adapter)
        
        return True
    
    def _evaluate_condition_string(
        self,
        condition: str,
        update: Any,
        adapter: Any
    ) -> bool:
        """
        Evaluate a simple condition string.
        
        Supports:
        - "user.{parameter} == {value}"
        - "user.{parameter} != {value}"
        - "user.{parameter} in [{value1}, {value2}]"
        - "user.is_admin"
        """
        import asyncio
        
        condition = condition.strip()
        
        # Handle "user.is_admin" style
        if condition.startswith("user.is_"):
            prop = condition[10:]  # Remove "user.is_"
            # This would need to be implemented in the adapter
            return False
        
        # Handle "user.{param} == {value}" style
        if " == " in condition:
            param, value = condition.split(" == ", 1)
            param = param.strip()
            value = value.strip().strip("'"").strip('"')
            
            if param.startswith("user."):
                param_name = param[5:]  # Remove "user."
                try:
                    user_value = asyncio.run(adapter.get_user_data(update, param_name))
                    return str(user_value) == value
                except Exception:
                    return False
        
        # Handle "user.{param} != {value}" style
        if " != " in condition:
            param, value = condition.split(" != ", 1)
            param = param.strip()
            value = value.strip().strip("'"").strip('"')
            
            if param.startswith("user."):
                param_name = param[5:]
                try:
                    user_value = asyncio.run(adapter.get_user_data(update, param_name))
                    return str(user_value) != value
                except Exception:
                    return False
        
        # Default: condition not met
        return False
```

### Menu Examples

**Static menu (like your main menu):**
```python
main_menu = MenuConfig(
    menu_id='main',
    title_key='heading_main',
    layout=[
        [ButtonConfig(
            translation_key='button_language',
            target_menu='language',
            action=ButtonAction.NAVIGATE
        )],
        [ButtonConfig(
            translation_key='button_timeframe',
            target_menu='time_extend',
            action=ButtonAction.NAVIGATE
        )],
        [ButtonConfig(
            translation_key='button_close',
            action=ButtonAction.CLOSE
        )]
    ]
)
```

**Menu with parameter selection (like your time_extend):**
```python
time_extend_menu = MenuConfig(
    menu_id='time_extend',
    title_key='heading_time_extend',
    parameter='time_extend',  # Default parameter for all buttons
    save_func='save_parameter',
    show_settings=True,
    layout=[
        [
            ButtonConfig(
                translation_key='button_one_day',
                action=ButtonAction.SELECT,
                value=1
                # parameter inherited from menu, target_menu defaults to current menu
            ),
            ButtonConfig(
                translation_key='button_two_days',
                action=ButtonAction.SELECT,
                value=2
            ),
            ButtonConfig(
                translation_key='button_three_days',
                action=ButtonAction.SELECT,
                value=3
            )
        ],
        [ButtonConfig(
            translation_key='button_back',
            target_menu='main',
            action=ButtonAction.BACK
        )]
    ]
)
```

**Dynamic menu example:**
```python
async def get_user_specific_buttons(update, context, adapter):
    """Generate buttons based on user's settings."""
    language = await adapter.get_user_language(update)
    
    buttons = []
    
    # Always show main options
    buttons.append([
        ButtonConfig(
            text="My Settings",
            target_menu='user_settings',
            action=ButtonAction.NAVIGATE
        )
    ])
    
    # Show language-specific options
    if language == 'EN':
        buttons.append([
            ButtonConfig(
                text="English Resources",
                target_menu='english_resources',
                action=ButtonAction.NAVIGATE
            )
        ])
    
    # Show admin options for admins
    user_id = await adapter.get_user_id(update)
    if user_id in [123, 456]:  # Admin users
        buttons.append([
            ButtonConfig(
                text="Admin Panel",
                target_menu='admin_panel',
                action=ButtonAction.NAVIGATE
            )
        ])
    
    return buttons

dynamic_menu = MenuConfig(
    menu_id='dynamic_main',
    title='Dynamic Menu',
    is_dynamic=True,
    layout_func=get_user_specific_buttons
)
```

---

## 4. Menu System Configuration

```python
@dataclass
class MenuSystemConfig:
    """
    Complete configuration for a menu system.
    
    Contains all menus, translations, and global settings.
    """
    # All menu configurations
    menus: Dict[str, MenuConfig] = field(default_factory=dict)
    
    # Translation dictionary
    translations: TranslationDict = field(default_factory=dict)
    
    # Default language
    default_language: str = "EN"
    
    # Global save functions
    save_functions: Dict[str, Callable] = field(default_factory=dict)
    
    # Global metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
```

### Complete Example (Migrated from your code)

```python
from telegram_menu import MenuConfig, ButtonConfig, ButtonAction

# Translations (from your language.py)
translations = {
    'button_language': {'DE': 'Sprache', 'EN': 'Language', 'FR': 'Langue'},
    'button_timeframe': {'DE': 'Vorhersagezeitraum', 'EN': 'Forecast timeframe', 'FR': 'Période de prévision'},
    'button_close': {'DE': 'Schließen', 'EN': 'Close', 'FR': 'Fermer'},
    'button_back': {'DE': 'Zurück', 'EN': 'Back', 'FR': 'Retour'},
    'button_one_day': {'DE': '1 Tag', 'EN': '1 day', 'FR': '1 jour'},
    'button_two_days': {'DE': '2 Tage', 'EN': '2 days', 'FR': '2 jours'},
    'button_three_days': {'DE': '3 Tage', 'EN': '3 days', 'FR': '3 jours'},
    'heading_main': {'DE': 'Einstellungen:', 'EN': 'Settings:', 'FR': 'Paramètres:'},
    'heading_time_extend': {'DE': 'Wie weit soll die Vorhersage...', 'EN': 'How far should...', 'FR': 'Quelle doit être...'},
}

# Menu configurations
menus = {
    'main': MenuConfig(
        menu_id='main',
        title_key='heading_main',
        layout=[
            [ButtonConfig(
                translation_key='button_language',
                target_menu='language_single',
                action=ButtonAction.NAVIGATE
            )],
            [ButtonConfig(
                translation_key='button_timeframe',
                target_menu='time_extend',
                action=ButtonAction.NAVIGATE
            )],
            [ButtonConfig(
                translation_key='button_close',
                action=ButtonAction.CLOSE
            )]
        ]
    ),
    
    'time_extend': MenuConfig(
        menu_id='time_extend',
        title_key='heading_time_extend',
        parameter='time_extend',
        save_func='save_parameter',
        show_settings=True,
        layout=[
            [
                ButtonConfig(
                    translation_key='button_one_day',
                    action=ButtonAction.SELECT,
                    value=1
                ),
                ButtonConfig(
                    translation_key='button_two_days',
                    action=ButtonAction.SELECT,
                    value=2
                ),
                ButtonConfig(
                    translation_key='button_three_days',
                    action=ButtonAction.SELECT,
                    value=3
                )
            ],
            [ButtonConfig(
                translation_key='button_back',
                target_menu='main',
                action=ButtonAction.BACK
            )]
        ]
    ),
    
    # ... other menus
}

# Complete system config
system_config = MenuSystemConfig(
    menus=menus,
    translations=translations,
    default_language='EN',
    save_functions={
        'save_parameter': save_parameter,  # Your existing function
        'toggle_parameter': toggle_parameter
    }
)
```

---

## 5. Callback Data Format & Handler Routing

### Callback Data Serialization

Buttons auto-generate callback_data as:
```
{target_menu}:{action}:{value}:{parameter}
```

Examples:
- `"time_extend:select:1:time_extend"` - Select value 1 for time_extend
- `"language_single:navigate"` - Navigate to language_single menu
- `"main:back"` - Go back to main menu
- `"main:close"` - Close menu

### Handler Registration

Instead of regex patterns, handlers are registered with:
```python
pattern = f"^{menu_id}:"  # Matches all callbacks for this menu
```

Example:
```python
# For time_extend menu:
# Pattern: "^time_extend:"
# Matches: "time_extend:select:1:time_extend", "time_extend:select:2:time_extend", etc.

# For main menu:
# Pattern: "^main:"
# Matches: "main:navigate", "main:close", etc.
```

### Special Cases

**No target_menu:**
- For buttons that stay in the same menu (like selecting a value), target_menu can be None
- callback_data: `:select:1:time_extend` or just `select:1:time_extend`
- But this doesn't help with routing!

**Solution:** If target_menu is None, use the current menu_id:
```python
def serialize_callback(self, current_menu_id: str) -> str:
    """Serialize with context of current menu."""
    if self.callback_data:
        return self.callback_data
    
    parts = []
    
    # Use target_menu if provided, otherwise current menu
    target = self.target_menu or current_menu_id
    parts.append(target)
    
    parts.append(self.action.value)
    
    if self.value is not None:
        parts.append(str(self.value))
    
    if self.parameter:
        parts.append(self.parameter)
    
    return ":".join(parts)
```

This ensures all callbacks are properly routable.

---

## 6. Comparison with Your Current Code

### Your Current Code (menu.py)
```python
menue_items = {
    'time_extend': {
        'pattern': '^c1',  # <-- Will be replaced by menu_id
        'keyboard_layout': [
            [dict(text_id='button_one_day', callback_data='c1__1')],  # <-- Structured
            [dict(text_id='button_two_days', callback_data='c1__2')],
            [dict(text_id='button_three_days', callback_data='c1__3')],
        ],
        'heading_id': 'heading_time_extend',
        'save_func_call': save_parameter,
        'parameter': 'time_extend',
        'show_settings': True,
    }
}

# Handler registration:
for key, setup in menue_items.items():
    bot.application.add_handler(
        CallbackQueryHandler(
            partial(create_menu_item(**setup), bot=bot),
            pattern=setup['pattern']  # <-- Uses pattern
        )
    )
```

### New Code
```python
menus = {
    'time_extend': MenuConfig(  # <-- menu_id = 'time_extend'
        menu_id='time_extend',  # <-- Replaces 'pattern'
        layout=[
            [ButtonConfig(  # <-- Structured config
                translation_key='button_one_day',  # <-- Replaces 'text_id'
                action=ButtonAction.SELECT,
                value=1
            )],
            [ButtonConfig(
                translation_key='button_two_days',
                action=ButtonAction.SELECT,
                value=2
            )],
            [ButtonConfig(
                translation_key='button_three_days',
                action=ButtonAction.SELECT,
                value=3
            )],
        ],
        title_key='heading_time_extend',  # <-- Replaces 'heading_id'
        save_func='save_parameter',  # <-- Replaces 'save_func_call'
        parameter='time_extend',
        show_settings=True,
    )
}

# Handler registration (in MenuRegistry):
for menu_config in menus.values():
    pattern = f"^{menu_config.menu_id}:"  # <-- Pattern based on menu_id
    handler = create_menu_handler(menu_config)
    application.add_handler(CallbackQueryHandler(handler, pattern=pattern))
```

---

## 7. Type Definitions (for config.py)

```python
from typing import TypedDict, Optional, Union, List, Dict, Callable, Any
from enum import Enum

# For backward compatibility with dict-based configs
class ButtonConfigDict(TypedDict, total=False):
    text: Optional[str]
    translation_key: Optional[str]
    target_menu: Optional[str]
    action: Optional[str]  # String version of ButtonAction
    value: Optional[Union[str, int, float]]
    parameter: Optional[str]
    condition: Optional[str]
    condition_func: Optional[Callable]
    custom_handler: Optional[Callable]
    callback_data: Optional[str]
    metadata: Optional[Dict[str, Any]]


class MenuConfigDict(TypedDict, total=False):
    menu_id: str
    title: Optional[str]
    title_key: Optional[str]
    image_path: Optional[str]
    layout: Optional[List[List[ButtonConfigDict]]]
    parameter: Optional[str]
    save_func: Optional[Union[str, Callable]]
    show_settings: Optional[bool]
    additional_setup: Optional[Dict[str, Any]]
    is_dynamic: Optional[bool]
    layout_func: Optional[Callable]
    parent_menu: Optional[str]
    metadata: Optional[Dict[str, Any]]


# Translation types
TranslationEntry = Dict[str, str]
TranslationDict = Dict[str, TranslationEntry]

# Complete system config
class MenuSystemConfigDict(TypedDict, total=False):
    menus: Dict[str, MenuConfigDict]
    translations: TranslationDict
    default_language: str
    save_functions: Dict[str, Callable]
    metadata: Dict[str, Any]
```

---

## 8. Summary of Changes from Your Current Code

| Old Field | New Field | Notes |
|-----------|-----------|-------|
| `pattern` | `menu_id` | Explicit identifier, replaces regex pattern |
| `text_id` | `translation_key` | Renamed for clarity |
| `text` (direct) | `text` | Same |
| `callback_data` | Auto-generated from fields | Still available as override |
| `keyboard_layout` | `layout` | Renamed, contains ButtonConfig instead of dict |
| `heading_id` | `title_key` | Renamed for clarity |
| `heading_text` (not in old) | `title` | Direct text alternative |
| `save_func_call` | `save_func` | Renamed, can be string or callable |
| `parameter` | `parameter` | Same |
| `show_settings` | `show_settings` | Same |
| `additional_setup` | `additional_setup` | Same |
| N/A | `action` | New: Explicit action type |
| N/A | `value` | New: Explicit value |
| N/A | `target_menu` | New: Explicit navigation target |
| N/A | `condition` | New: Simple condition string |
| N/A | `condition_func` | New: Custom condition function |
| N/A | `is_dynamic` | New: Dynamic menu flag |
| N/A | `layout_func` | New: Dynamic layout generator |
| N/A | `parent_menu` | New: Default back target |
| N/A | `metadata` | New: Additional data |

---

## 9. Questions for You

1. **Callback Data Format:** Do you agree with `menu_id:action:value:parameter`? Should we use a different separator (not `:`)?

2. **Condition String Syntax:** I proposed a simple syntax like `"user.language == 'EN'"`. Should we support more complex expressions? Or is this sufficient?

3. **Dynamic Menus:** The `layout_func` approach requires async functions. Does this work for your use case?

4. **Backward Compatibility:** Should we support loading old-style `menue_items` dictionaries and auto-convert them?

5. **Validation:** Should we add validation (e.g., check that `menu_id` is unique, that `parameter` is set when `action` is SELECT)?

6. **Serialization:** For the `save_func` field, should we only support string references to built-in functions, or also allow direct callable assignment?

---

## 10. Next Steps

Once you approve this data structure design, we can proceed to implement:

1. **config.py** - Type definitions
2. **models.py** - Dataclasses (ButtonConfig, MenuConfig, MenuSystemConfig)
3. **keyboard.py** - KeyboardGenerator class
4. **handlers.py** - Menu handler factories
5. **registry.py** - MenuRegistry class
6. **adapters.py** - BotAdapter interface

**Please review this detailed design and let me know if you'd like any changes!**


---

## 10. Save Function Architecture (New Section)

### SaveContext Object

To support custom user-defined save functions while maintaining type safety and flexibility, we introduce **SaveContext**:

```python
from dataclasses import dataclass
from typing import Optional, Any, Dict, Union, Callable, Awaitable, TYPE_CHECKING

if TYPE_CHECKING:
    from telegram import Update
    from telegram.ext import ContextTypes
    from .adapters import BotAdapter
    from .models import ButtonConfig, MenuConfig


@dataclass
class SaveContext:
    """
    Context object passed to all save functions.
    
    Provides complete information for save operations:
    - Bot update and context
    - Adapter for user data
    - Parameter and value to save
    - Full button and menu configuration
    - Additional setup data
    
    This allows save functions to be completely flexible while
    receiving all necessary information in a type-safe manner.
    """
    # Bot context
    update: Update
    context: ContextTypes.DEFAULT_TYPE
    
    # Adapter for user data operations
    adapter: 'BotAdapter'
    
    # What to save
    parameter: str
    value: Any
    
    # Configuration context
    button_config: 'ButtonConfig'
    menu_config: 'MenuConfig'
    additional_setup: Dict[str, Any]
```

### Save Function Type

```python
from typing import Union, Callable, Awaitable

# Type alias for save functions (supports both sync and async)
SaveFunc = Union[
    Callable[[SaveContext], None],
    Callable[[SaveContext], Awaitable[None]]
]
```

### Built-in Save Functions

```python
async def save_parameter(save_context: SaveContext) -> None:
    """
    Save a parameter value for the user.
    
    This is the primary save function for most use cases.
    It saves the selected value to the user's data store.
    """
    user_id = await save_context.adapter.get_user_id(save_context.update)
    
    # Try to convert value to int or float if possible
    converted_value = save_context.value
    if isinstance(save_context.value, str):
        try:
            converted_value = int(save_context.value)
        except ValueError:
            try:
                converted_value = float(save_context.value)
            except ValueError:
                pass  # Keep as string
    
    data = {"tg_id": user_id, save_context.parameter: converted_value}
    data.update(save_context.additional_setup)
    
    await save_context.adapter.save_user_data(save_context.update, data)


async def toggle_parameter(save_context: SaveContext) -> None:
    """
    Toggle a boolean or yes/no parameter.
    
    Supports both boolean values (True/False) and string values ('yes'/'no').
    """
    user_id = await save_context.adapter.get_user_id(save_context.update)
    
    current = await save_context.adapter.get_user_data(
        save_context.update, 
        save_context.parameter
    )
    
    # Handle different current value types
    if isinstance(current, bool):
        new_value = not current
    elif current == 'yes':
        new_value = 'no'
    elif current == 'no':
        new_value = 'yes'
    elif current is None:
        new_value = 'yes'  # Default to yes if not set
    else:
        new_value = not current  # Try boolean conversion
    
    data = {"tg_id": user_id, save_context.parameter: new_value}
    data.update(save_context.additional_setup)
    
    await save_context.adapter.save_user_data(save_context.update, data)
```

### Custom Save Functions

Users can define any save function with the SaveContext parameter:

```python
# Example 1: Save to MongoDB
async def save_to_mongodb(save_context: SaveContext) -> None:
    from myapp.database import get_db
    db = get_db()
    
    user_id = await save_context.adapter.get_user_id(save_context.update)
    
    update_data = {
        save_context.parameter: save_context.value,
        **save_context.additional_setup
    }
    
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": update_data}
    )


# Example 2: Save with validation
async def save_with_validation(save_context: SaveContext) -> None:
    """Only save if value passes validation."""
    from myapp.validation import validate_parameter
    
    if not validate_parameter(save_context.parameter, save_context.value):
        # Could optionally send error message to user here
        # For now, just silently skip
        return
    
    # Use built-in save function
    await save_parameter(save_context)


# Example 3: Sync save function (also supported)
def save_to_json_file(save_context: SaveContext) -> None:
    """Save user preferences to JSON file."""
    import json
    import os
    
    user_id = save_context.adapter.get_user_id(save_context.update)
    filepath = f"data/user_preferences/{user_id}.json"
    
    data = {
        save_context.parameter: save_context.value,
        **save_context.additional_setup
    }
    
    os.makedirs("data/user_preferences", exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)


# Example 4: Complex business logic
async def save_premium_feature(save_context: SaveContext) -> None:
    """Save premium feature settings with additional logic."""
    user_id = await save_context.adapter.get_user_id(save_context.update)
    
    # Check if user has premium access
    is_premium = await save_context.adapter.get_user_data(
        save_context.update, 
        "is_premium"
    )
    
    if not is_premium:
        # Send message that this feature requires premium
        await save_context.context.bot.send_message(
            chat_id=user_id,
            text="This feature requires premium subscription."
        )
        return
    
    # Save the setting
    data = {"tg_id": user_id, save_context.parameter: save_context.value}
    data.update(save_context.additional_setup)
    await save_context.adapter.save_user_data(save_context.update, data)
```

### Save Function Registration

The MenuRegistry class handles save function registration and lookup:

```python
from typing import Dict

class MenuRegistry:
    """
    Registry for managing menus and save functions.
    """
    
    def __init__(self, bot_adapter: BotAdapter):
        self.bot_adapter = bot_adapter
        self.menus: Dict[str, MenuConfig] = {}
        self.save_functions: Dict[str, SaveFunc] = {
            'save_parameter': save_parameter,
            'toggle_parameter': toggle_parameter,
        }
    
    def register_save_function(self, name: str, func: SaveFunc) -> None:
        """
        Register a custom save function.
        
        Args:
            name: Unique identifier for this save function
            func: The save function (sync or async)
        """
        self.save_functions[name] = func
    
    def register_save_functions(self, funcs: Dict[str, SaveFunc]) -> None:
        """
        Register multiple save functions at once.
        
        Args:
            funcs: Dictionary of {name: function}
        """
        self.save_functions.update(funcs)
    
    def get_save_function(self, name: str) -> SaveFunc:
        """
        Get a registered save function by name.
        
        Args:
            name: The save function name
            
        Returns:
            The save function
            
        Raises:
            KeyError: If save function is not registered
        """
        return self.save_functions[name]
    
    def has_save_function(self, name: str) -> bool:
        """Check if a save function is registered."""
        return name in self.save_functions
```

### Integration with MenuConfig

The MenuConfig class uses save function names:

```python
# In your menu configuration:
menus = {
    'time_extend': MenuConfig(
        menu_id='time_extend',
        title_key='heading_time_extend',
        parameter='time_extend',  # Default parameter for this menu
        save_func='save_parameter',  # Use built-in save function
        layout=[
            [
                ButtonConfig(
                    translation_key='button_one_day',
                    action=ButtonAction.SELECT,
                    value=1
                    # parameter and target_menu are optional (inherit from menu)
                )
            ]
        ]
    ),
    
    'premium_settings': MenuConfig(
        menu_id='premium_settings',
        title_key='heading_premium',
        save_func='save_premium_feature',  # Use custom save function
        layout=[...]
    )
}

# Registration:
registry = MenuRegistry(MyBotAdapter())
registry.register_menus(menus)
registry.register_save_function('save_premium_feature', save_premium_feature)
```

### Handler Integration

The menu item handler integrates with SaveContext as follows:

```python
# In handlers.py
import asyncio
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import ButtonConfig, MenuConfig
    from .registry import MenuRegistry


class MenuHandlerFactory:
    """Factory for creating menu handlers."""
    
    def __init__(self, registry: MenuRegistry):
        self.registry = registry
    
    def create_menu_item_handler(
        self,
        menu_config: MenuConfig
    ) -> Callable:
        """Create a handler for menu item interactions."""
        
        async def menu_item_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
            query = update.callback_query
            if not query or not query.data:
                return
            
            # Parse callback_data
            parts = query.data.split(":")
            target_menu = parts[0]
            action_str = parts[1] if len(parts) > 1 else "navigate"
            value = parts[2] if len(parts) > 2 else None
            parameter = parts[3] if len(parts) > 3 else menu_config.parameter
            
            action = ButtonAction(action_str)
            
            # Find the button config that matches this callback
            button_config = self._find_button_config(menu_config, target_menu, value)
            
            # Execute save function if needed
            if menu_config.save_func and action in (ButtonAction.SELECT, ButtonAction.TOGGLE):
                save_func = self.registry.get_save_function(menu_config.save_func)
                
                save_context = SaveContext(
                    update=update,
                    context=context,
                    adapter=self.registry.bot_adapter,
                    parameter=parameter or menu_config.parameter,
                    value=value,
                    button_config=button_config,
                    menu_config=menu_config,
                    additional_setup=menu_config.additional_setup
                )
                
                # Call save function (support both sync and async)
                try:
                    if asyncio.iscoroutinefunction(save_func):
                        await save_func(save_context)
                    else:
                        save_func(save_context)
                except Exception as e:
                    # Log error but don't break the menu
                    import logging
                    logging.getLogger(__name__).exception(
                        f"Error in save function '{menu_config.save_func}'"
                    )
            
            # Continue with menu display logic...
            await self._display_menu(update, context, menu_config, button_config)
        
        return menu_item_handler
    
    def _find_button_config(
        self,
        menu_config: MenuConfig,
        target_menu: str,
        value: Any
    ) -> Optional[ButtonConfig]:
        """Find the button config that matches the callback."""
        for row in menu_config.layout:
            for button in row:
                # Match by target_menu and value
                if button.target_menu == target_menu:
                    if value is not None and str(button.value) == str(value):
                        return button
                    # If no value specified, return first matching button
                    if value is None:
                        return button
        return None
```

### Summary of Benefits

| Feature | Benefit |
|---------|---------|
| ✅ **SaveContext** | Provides all necessary data in a clean, type-safe object |
| ✅ **Flexible signature** | Works with both sync and async functions |
| ✅ **Registration system** | Easy to add custom save functions |
| ✅ **Built-in functions** | Common save operations provided out-of-the-box |
| ✅ **Error handling** | Errors in save functions don't break the menu |
| ✅ **Decoupling** | Save functions don't depend on specific bot implementation |
| ✅ **Testability** | Easy to test save functions with mock SaveContext |
| ✅ **Extensibility** | Can add any custom logic (validation, notifications, etc.) |

### Migration from Your Current Code

Your current `save_parameter` function:
```python
def save_parameter(update, context, parameter, additional_setup, bot):
    user_id = bot._get_user_id(update)
    query = update.callback_query
    para_value = try_int_float(query["data"].split('__')[-1])
    data_to_submit = {"tg_id": user_id, parameter: para_value}
    data_to_submit.update(additional_setup)
    bot.db.update_table('user', data_to_submit)
```

With the new system, you have two options:

**Option A: Use built-in save_parameter with BotAdapter**
```python
class MyBotAdapter(BotAdapter):
    async def get_user_id(self, update):
        return update.effective_chat.id
    
    async def save_user_data(self, update, data):
        # Your bot.db.update_table logic
        self.bot.db.update_table('user', data)

# The built-in save_parameter will work with your adapter
```

**Option B: Create custom save function that matches your signature**
```python
def my_save_parameter(save_context: SaveContext) -> None:
    # Extract data from SaveContext
    update = save_context.update
    parameter = save_context.parameter
    additional_setup = save_context.additional_setup
    
    # Call your existing function
    bot = get_bot_from_update(update)  # You'd need to implement this
    save_parameter(update, None, parameter, additional_setup, bot)

# Register and use
registry.register_save_function('my_save', my_save_parameter)
```

The first option (A) is recommended as it's cleaner and more maintainable.

---

## 11. Updated Questions and Answers

### Q1: Callback Data Format
**Answer:** `menu_id:action:value:parameter` with `:` separator works well. It's parseable, fits within 64 bytes, and is human-readable.

### Q2: Condition String Syntax
**Answer:** Simple syntax like `"user.language == 'EN'"` is sufficient for most cases. The condition_func provides flexibility for complex cases.

### Q3: Dynamic Menus with Async
**Answer:** Yes, `layout_func` being async works. Users can use `await` in their dynamic menu generators to fetch data from databases, etc.

### Q4: Backward Compatibility
**Answer:** We can support loading old-style dicts by providing a conversion utility:
```python
def convert_legacy_menu(legacy_dict: dict) -> MenuConfig:
    """Convert old menue_items dict to new MenuConfig."""
    return MenuConfig(
        menu_id=legacy_dict.get('pattern', ''),
        title_key=legacy_dict.get('heading_id'),
        parameter=legacy_dict.get('parameter'),
        save_func=legacy_dict.get('save_func_call'),
        show_settings=legacy_dict.get('show_settings', False),
        additional_setup=legacy_dict.get('additional_setup', {}),
        layout=self._convert_legacy_layout(legacy_dict.get('keyboard_layout', []))
    )
```

### Q5: Validation
**Answer:** Yes, we should add validation. We can use Pydantic or dataclass validation, or add explicit validation methods.

### Q6: Save Function Signature
**Answer:** Save functions receive SaveContext and can be sync or async. They can return None or a value (for future use like validation feedback).
