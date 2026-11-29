"""
Type definitions and constants for the telegram-menu package.

This module contains TypedDict definitions for configuration structures,
which allows for both dictionary-based configuration (for JSON/YAML files)
and dataclass-based configuration (for Python code).
"""

from typing import TypedDict, Optional, Union, List, Dict, Callable, Any
from enum import Enum


# ============================================================================
# Translation Types
# ============================================================================

TranslationEntry = Dict[str, str]
"""A single translation entry: {language_code: translated_text}"""

TranslationDict = Dict[str, TranslationEntry]
"""Complete translation dictionary: {translation_key: {language_code: text}}"""


# ============================================================================
# Button Action Types
# ============================================================================

class ButtonAction(str, Enum):
    """
    Enum of supported button actions.
    
    1-char values per the compact callback data format:
    {short_id}:{action}:{base64_payload}
    
    Back and close navigation use NAVIGATE with special targets
    (`_back`, `_close`, `_root`) instead of dedicated actions.
    """
    NAVIGATE = "n"
    SELECT = "s"
    TOGGLE = "t"


# ============================================================================
# Configuration Dictionary Types
# ============================================================================

class ButtonConfigDict(TypedDict, total=False):
    """
    Dictionary-based configuration for a button.
    
    This allows buttons to be defined as dictionaries, which is useful for
    loading from JSON or YAML configuration files.
    
    All fields are optional and have sensible defaults.
    Either `text` or `translation_key` should be provided.
    """
    # Display
    text: Optional[str]
    translation_key: Optional[str]
    
    # Navigation
    target_menu: Optional[str]
    action: Optional[str]  # String version of ButtonAction
    
    # User Input
    value: Optional[Union[str, int, float]]
    parameter: Optional[str]
    
    # Visibility
    visible: Optional[Callable]  # (update, context, store) -> bool
    
    # Legacy Support
    callback_data: Optional[str]
    show_para: Optional[str]  # For backward compatibility
    
    # Metadata
    metadata: Optional[Dict[str, Any]]


class MenuConfigDict(TypedDict, total=False):
    """
    Dictionary-based configuration for a menu.
    
    This allows menus to be defined as dictionaries for loading from
    configuration files.
    """
    # Identification
    menu_id: str
    pattern: Optional[str]  # For backward compatibility
    
    # Display
    title: Optional[str]
    title_key: Optional[str]
    image_path: Optional[str]
    
    # Layout
    layout: Optional[List[List[ButtonConfigDict]]]
    keyboard_layout: Optional[List[List[ButtonConfigDict]]]  # Legacy
    
    # Parameter Handling
    parameter: Optional[str]
    save_func: Optional[Union[str, Callable]]
    save_func_call: Optional[Callable]  # Legacy
    show_settings: Optional[bool]
    additional_setup: Optional[Dict[str, Any]]
    
    # Navigation
    parent_menu: Optional[str]
    
    # Metadata
    metadata: Optional[Dict[str, Any]]


class MenuSystemConfigDict(TypedDict, total=False):
    """
    Complete system configuration as a dictionary.
    
    This can be loaded from JSON or YAML files.
    """
    menus: Dict[str, MenuConfigDict]
    translations: TranslationDict
    default_language: str
    save_functions: Dict[str, Callable]
    metadata: Dict[str, Any]


# ============================================================================
# Save Function Types
# ============================================================================

from typing import TYPE_CHECKING, Union, Callable, Awaitable

if TYPE_CHECKING:
    from .models import SaveContext

SaveFunc = Union[
    Callable[["SaveContext"], None],
    Callable[["SaveContext"], Awaitable[None]]
]
"""Type alias for save functions (supports both sync and async)."""


# ============================================================================
# Constants
# ============================================================================

DEFAULT_LANGUAGE = "en"
"""Default language code."""

CALLBACK_DATA_SEPARATOR = ":"
CALLBACK_DATA_MAX_LENGTH = 64
"""Telegram's hard limit for callback_data strings, in bytes."""
"""Separator used in auto-generated callback_data."""

MAX_CALLBACK_DATA_LENGTH = 64
"""Maximum length for Telegram callback_data (bytes)."""
