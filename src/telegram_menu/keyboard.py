"""
Keyboard generation for the telegram-menu package.

This module provides the KeyboardGenerator class which creates Telegram
InlineKeyboardMarkup objects from menu button configurations.
"""

from typing import Optional, Dict, Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .config import ButtonAction, TranslationDict
from .exceptions import CallbackDataError
from .models import ButtonConfig


class KeyboardGenerator:
    """
    Generates Telegram inline keyboards from button configurations.
    
    This class takes button configurations (either as ButtonConfig objects
    or as dictionaries) and generates InlineKeyboardMarkup objects that
    can be used with Telegram bot messages.
    
    Features:
    - Supports both ButtonConfig objects and dictionary configurations
    - Handles translations for button text
    - Supports suffixes for dynamic button text
    - Generates callback_data automatically or uses explicit values
    """
    
    def __init__(
        self,
        translations: Optional[TranslationDict] = None,
        default_language: str = "en"
    ):
        """
        Initialize the keyboard generator.
        
        Args:
            translations: Optional translation dictionary
            default_language: Default language to use for translations
        """
        self.translations = translations or {}
        self.default_language = default_language
    
    def generate(
        self,
        layout: list,
        language: str = "",
        suffixes: Optional[Dict[str, str]] = None,
        current_menu_id: Optional[str] = None
    ) -> InlineKeyboardMarkup:
        """
        Generate an InlineKeyboardMarkup from a button layout.
        
        Args:
            layout: 2D list of button configurations (ButtonConfig or dict)
            language: Current language for translations
            suffixes: Optional dict of {parameter_name: suffix_text} for dynamic text
            current_menu_id: Current menu ID (for generating callback_data)
            
        Returns:
            InlineKeyboardMarkup ready to be sent with Telegram messages
        """
        if not language:
            language = self.default_language
        
        suffixes = suffixes or {}
        button_rows = []
        
        for row in layout:
            if not row:
                continue
            
            button_columns = []
            for button in row:
                btn = self._create_button(
                    button,
                    language=language,
                    suffixes=suffixes,
                    current_menu_id=current_menu_id
                )
                if btn:
                    button_columns.append(btn)
            
            if button_columns:
                button_rows.append(button_columns)
        
        return InlineKeyboardMarkup(button_rows)
    
    def _create_button(
        self,
        button: Any,
        language: str,
        suffixes: Dict[str, str],
        current_menu_id: Optional[str]
    ) -> Optional[InlineKeyboardButton]:
        """
        Create a single InlineKeyboardButton from a button configuration.
        
        Args:
            button: ButtonConfig object or dict
            language: Current language
            suffixes: Suffix dictionary
            current_menu_id: Current menu ID
            
        Returns:
            InlineKeyboardButton or None if button is invalid
        """
        # Get button text
        text = self._get_button_text(button, language, suffixes)
        if not text:
            return None
        
        # Get callback_data
        callback_data = self._get_callback_data(button, current_menu_id)
        
        return InlineKeyboardButton(text=text, callback_data=callback_data)
    
    def _get_button_text(
        self,
        button: Any,
        language: str,
        suffixes: Dict[str, str]
    ) -> str:
        """
        Get the display text for a button.
        
        Handles both ButtonConfig objects and dictionary configurations.
        Also applies suffixes if specified.
        
        Args:
            button: ButtonConfig or dict
            language: Current language
            suffixes: Dict of {parameter_name: suffix_text}
            
        Returns:
            The text to display on the button
        """
        # Extract text from button config
        if isinstance(button, dict):
            # Dictionary-based config
            text = button.get('text')
            translation_key = button.get('translation_key') or button.get('text_id')
            show_para = button.get('show_para')
        else:
            # ButtonConfig object
            text = button.text
            translation_key = button.translation_key
            show_para = button.show_para
        
        # Use direct text if provided
        if text:
            base_text = text
        elif translation_key:
            # Try to get from translations
            if self.translations and translation_key in self.translations:
                base_text = self.translations[translation_key].get(language, translation_key)
            else:
                base_text = translation_key
        else:
            base_text = ""
        
        # Apply suffix if specified
        if show_para and show_para in suffixes:
            base_text += suffixes[show_para]
        
        return base_text
    
    def _get_callback_data(
        self,
        button: Any,
        current_menu_id: Optional[str]
    ) -> str:
        """
        Get the callback_data for a button.
        
        ButtonConfig objects are serialized with the compact format from
        design_specification.md section 2.1. Dictionary configurations are
        converted to ButtonConfig first; an explicit 'callback_data' key
        in a dictionary takes precedence over serialization.
        
        Args:
            button: ButtonConfig or dict
            current_menu_id: Current menu ID (source of the short_id)
            
        Returns:
            The callback_data string
            
        Raises:
            CallbackDataError: If the serialized data exceeds 64 bytes,
                or a dictionary action is not a valid ButtonAction value
        """
        if isinstance(button, dict):
            if button.get('callback_data'):
                return button['callback_data']
            
            action = button.get('action', ButtonAction.NAVIGATE)
            if isinstance(action, str):
                try:
                    action = ButtonAction(action)
                except ValueError:
                    raise CallbackDataError(
                        f"Unsupported action: {action!r}"
                    ) from None
            
            button = ButtonConfig(
                target_menu=button.get('target_menu'),
                action=action,
                value=button.get('value'),
                parameter=button.get('parameter'),
                metadata=button.get('metadata', {}),
            )
        
        if button.callback_data:
            return button.callback_data
        
        return button.serialize_callback(current_menu_id or "")
    
    def generate_from_dict(
        self,
        layout: list,
        language: str = "",
        suffixes: Optional[Dict[str, str]] = None,
        current_menu_id: Optional[str] = None
    ) -> InlineKeyboardMarkup:
        """
        Generate keyboard from dictionary-based button configurations.
        
        This is a convenience method for when buttons are defined as dicts
        (e.g., loaded from JSON/YAML files).
        
        Args:
            layout: 2D list of button dicts
            language: Current language
            suffixes: Optional suffix dictionary
            current_menu_id: Current menu ID
            
        Returns:
            InlineKeyboardMarkup
        """
        return self.generate(
            layout=layout,
            language=language,
            suffixes=suffixes,
            current_menu_id=current_menu_id
        )
