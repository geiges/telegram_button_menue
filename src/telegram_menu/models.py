"""
Data models for the telegram-menu package.

This module contains the core dataclasses for menu configuration.
"""

import base64
import json

from dataclasses import dataclass, field
from typing import Callable, Optional, Union, List, Dict, Any
from enum import Enum

from .config import (
    CALLBACK_DATA_MAX_LENGTH,
    CALLBACK_DATA_SEPARATOR,
    ButtonAction,
    TranslationDict,
)
from .exceptions import CallbackDataError
from .storage import UserDataStore

from telegram import Update
from telegram.ext import ContextTypes


# ============================================================================
# Button Configuration
# ============================================================================

@dataclass
class ButtonConfig:
    """
    Configuration for a single menu button.
    
    All fields are optional and have sensible defaults.
    Either `text` or `translation_key` must be provided for the button to display.
    
    Attributes:
        text: Direct text to display on the button
        translation_key: Key to look up in translations dict
        target_menu: Menu ID to navigate to when button is clicked
            (special targets: '_back', '_close', '_root')
        action: The action type (navigate, select, toggle)
        value: Value to save/select (for SELECT/TOGGLE actions)
        parameter: Which user parameter this affects
        visible: Optional callable (update, context, store) -> bool;
            the button is only shown if it returns True
        callback_data: Manual callback_data override (legacy support)
        show_para: Parameter to show as suffix (legacy support)
        metadata: Additional metadata, serialized into callback_data
    """
    
    # Display
    text: Optional[str] = None
    translation_key: Optional[str] = None
    
    # Navigation
    target_menu: Optional[str] = None
    action: ButtonAction = ButtonAction.NAVIGATE
    
    # User Input
    value: Optional[Union[str, int, float]] = None
    parameter: Optional[str] = None
    
    # Visibility
    visible: Optional[Callable[..., bool]] = None
    
    # Legacy Support
    callback_data: Optional[str] = None
    show_para: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_display_text(self, translations: Optional[TranslationDict], language: str) -> str:
        """
        Get the display text for this button in the specified language.
        
        Args:
            translations: Optional translation dictionary
            language: Language code (e.g., 'en', 'de', 'fr')
            
        Returns:
            The text to display on the button
        """
        if self.text:
            return self.text
        if self.translation_key and translations:
            return translations.get(self.translation_key, {}).get(language, self.translation_key)
        return self.translation_key or self.text or ""
    
    def serialize_callback(self, menu_id: str) -> str:
        """
        Serialize this button to the compact callback data format.
        
        Format: {short_id}:{action}:{base64_payload}
        - short_id: First 2 characters of the containing menu's ID
        - action: 1-char ButtonAction value (n, s, t)
        - payload: URL-safe base64 of the JSON payload
          {"t": target_menu, "v": value, "p": parameter}, merged with
          any button metadata keys
        
        The result is guaranteed to be at most CALLBACK_DATA_MAX_LENGTH
        (64) bytes, Telegram's limit for callback_data.
        
        Args:
            menu_id: ID of the menu this button belongs to
            
        Returns:
            The callback_data string
            
        Raises:
            CallbackDataError: If the serialized data would exceed the
                64-byte limit (a truncated payload could not be parsed
                back, so truncating silently is not an option)
        """
        payload: Dict[str, Any] = {}
        if self.target_menu:
            payload['t'] = self.target_menu
        if self.value is not None:
            payload['v'] = self.value
        if self.parameter:
            payload['p'] = self.parameter
        payload.update(self.metadata)
        
        short_id = menu_id[:2]
        encoded = base64.urlsafe_b64encode(
            json.dumps(payload, separators=(',', ':')).encode('utf-8')
        ).decode('ascii')
        callback = CALLBACK_DATA_SEPARATOR.join(
            (short_id, self.action.value, encoded)
        )
        if len(callback) > CALLBACK_DATA_MAX_LENGTH:
            raise CallbackDataError(
                f"Serialized callback data exceeds "
                f"{CALLBACK_DATA_MAX_LENGTH} bytes",
                callback_data=callback[:CALLBACK_DATA_MAX_LENGTH],
            )
        return callback


def parse_callback_data(callback_data: str) -> Dict[str, Any]:
    """
    Parse callback data produced by ButtonConfig.serialize_callback.
    
    Inverse of the serialization in design_specification.md section 2.1.
    
    Args:
        callback_data: The callback data string from a Telegram update
        
    Returns:
        Dict with 'short_id' and 'action' (1-char string), plus the
        payload keys: 't' (target menu), 'v' (value), 'p' (parameter)
        and any button metadata keys.
        
    Raises:
        CallbackDataError: If the callback data does not match the
            expected format or the payload cannot be decoded
    """
    parts = callback_data.split(CALLBACK_DATA_SEPARATOR, 2)
    if len(parts) < 3:
        raise CallbackDataError(
            "Callback data does not match the "
            "'{short_id}:{action}:{base64_payload}' format",
            callback_data=callback_data,
        )
    
    short_id, action, encoded_payload = parts
    
    result: Dict[str, Any] = {
        'short_id': short_id,
        'action': action,
    }
    
    padded = encoded_payload + '=' * (-len(encoded_payload) % 4)
    try:
        decoded = base64.urlsafe_b64decode(padded.encode('utf-8'))
        result.update(json.loads(decoded.decode('utf-8')))
    except (ValueError, UnicodeDecodeError) as exc:
        raise CallbackDataError(
            "Failed to decode callback data payload",
            callback_data=callback_data,
        ) from exc
    
    return result


# ============================================================================
# Menu Configuration
# ============================================================================

@dataclass
class MenuConfig:
    """
    Configuration for a complete menu.
    
    A menu consists of a title, a 2D layout of buttons, and various settings
    for parameter handling and display.
    
    Attributes:
        menu_id: Unique identifier for this menu (replaces 'pattern')
        title: Direct title text
        title_key: Translation key for title
        image_path: Optional image to display with menu
        layout: 2D array of buttons (rows x columns)
        parameter: Default parameter name for this menu
        save_func: Name of save function to use
        show_settings: Whether to display current parameter value
        additional_setup: Additional data to pass to save functions
        parent_menu: Default menu to return to (for BACK buttons)
        metadata: Additional metadata for this menu
    """
    
    # Identification
    menu_id: str
    pattern: Optional[str] = None  # For backward compatibility
    
    # Display
    title: Optional[str] = None
    title_key: Optional[str] = None
    image_path: Optional[str] = None
    
    # Layout
    layout: List[List[ButtonConfig]] = field(default_factory=list)
    
    # Parameter Handling
    parameter: Optional[str] = None
    save_func: Optional[Union[str, Callable]] = None
    show_settings: bool = False
    additional_setup: Dict[str, Any] = field(default_factory=dict)
    
    # Navigation
    parent_menu: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_title(self, translations: Optional[TranslationDict], language: str) -> str:
        """
        Get the title for this menu in the specified language.
        
        Args:
            translations: Optional translation dictionary
            language: Language code
            
        Returns:
            The menu title
        """
        if self.title:
            return self.title
        if self.title_key and translations:
            return translations.get(self.title_key, {}).get(language, self.title_key)
        return self.menu_id
    
    def get_effective_layout(
        self,
        update: Optional[Any] = None,
        context: Optional[Any] = None,
        store: Optional[Any] = None,
        translations: Optional[TranslationDict] = None,
        language: str = "en"
    ) -> List[List[ButtonConfig]]:
        """
        Get the layout, filtered by button visibility.
        
        Buttons with a `visible` callback are only kept if it returns True.
        If update, context or store are missing (e.g. when rendering for
        validation without a real update), the full layout is returned.
        
        Args:
            update: Telegram update object
            context: Telegram context object
            store: User data store
            translations: Translation dictionary (passed through for
                symmetry with get_title; visibility callbacks read the
                store, not translations)
            language: Current language
            
        Returns:
            The (possibly filtered) layout
        """
        if not update or not context or not store:
            return self.layout
        
        filtered_layout = []
        for row in self.layout:
            filtered_row = [
                button for button in row
                if not button.visible or button.visible(update, context, store)
            ]
            if filtered_row:
                filtered_layout.append(filtered_row)
        return filtered_layout


# ============================================================================
# Menu System Configuration
# ============================================================================

@dataclass
class MenuSystemConfig:
    """
    Complete configuration for a menu system.
    
    Contains all menus, translations, and global settings.
    """
    
    menus: Dict[str, MenuConfig] = field(default_factory=dict)
    translations: TranslationDict = field(default_factory=dict)
    default_language: str = "en"
    save_functions: Dict[str, Callable] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# Save Context
# ============================================================================

@dataclass
class SaveContext:
    """
    Context object passed to all save functions.
    
    Provides complete information for save operations:
    - Bot update and context
    - Store for per-user data operations
    - What to save (parameter and value)
    - Configuration context (button and menu configs)
    - Additional setup data
    
    This allows save functions to be completely flexible while
    receiving all necessary information in a type-safe manner.
    """
    
    # Bot context
    update: Update
    context: ContextTypes.DEFAULT_TYPE
    
    # Store for per-user data operations
    store: 'UserDataStore'
    
    # What to save
    parameter: str
    value: Any
    
    # Configuration context
    button_config: ButtonConfig
    menu_config: MenuConfig
    additional_setup: Dict[str, Any]
