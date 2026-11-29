"""Exceptions raised by the telegram-menu package."""


class MenuError(Exception):
    """Base class for all errors raised by this package."""


class MenuConfigError(MenuError):
    """The menu dict is invalid (typo in a key, unknown target menu, ...).

    Raised when the MenuRegistry is created or registered, so mistakes show
    up at bot start instead of when a user presses a button.
    """


class SaveFunctionError(MenuError):
    """A save function raised an exception. The original is in __cause__."""
