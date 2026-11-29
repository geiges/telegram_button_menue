"""
Custom exceptions for the telegram-menu package.
"""


class MenuError(Exception):
    """
    Base exception for menu-related errors.
    """
    pass


class MenuConfigError(MenuError):
    """
    Exception raised when there's a configuration error.
    
    This can occur when:
    - Required fields are missing
    - Invalid values are provided
    - Menu IDs are not unique
    """
    
    def __init__(self, message: str, menu_id: str = "", field: str = ""):
        self.menu_id = menu_id
        self.field = field
        if menu_id and field:
            message = f"{message} (menu: {menu_id}, field: {field})"
        elif menu_id:
            message = f"{message} (menu: {menu_id})"
        super().__init__(message)


class SaveFunctionError(MenuError):
    """
    Exception raised when a save function fails.
    
    This wraps exceptions from save functions to provide context.
    """
    
    def __init__(self, message: str, save_func_name: str = "", original_exception: Exception = None):
        self.save_func_name = save_func_name
        self.original_exception = original_exception
        if save_func_name:
            message = f"{message} (save function: {save_func_name})"
        super().__init__(message)


class MenuNotFoundError(MenuError):
    """
    Exception raised when a requested menu is not found.
    """
    
    def __init__(self, menu_id: str):
        self.menu_id = menu_id
        super().__init__(f"Menu '{menu_id}' not found")


class HandlerRegistrationError(MenuError):
    """
    Exception raised when handler registration fails.
    """
    
    def __init__(self, message: str, menu_id: str = ""):
        self.menu_id = menu_id
        if menu_id:
            message = f"{message} (menu: {menu_id})"
        super().__init__(message)


class CallbackDataError(MenuError):
    """
    Exception raised when callback data parsing fails.
    """
    
    def __init__(self, message: str, callback_data: str = ""):
        self.callback_data = callback_data
        if callback_data:
            message = f"{message} (callback_data: {callback_data})"
        super().__init__(message)


class TranslationError(MenuError):
    """
    Exception raised when translation fails.
    """
    
    def __init__(self, message: str, key: str = "", language: str = ""):
        self.key = key
        self.language = language
        if key and language:
            message = f"{message} (key: {key}, language: {language})"
        elif key:
            message = f"{message} (key: {key})"
        super().__init__(message)
