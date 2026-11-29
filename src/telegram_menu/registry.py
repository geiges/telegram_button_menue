"""MenuRegistry: load a menu dict and register its handlers with a bot."""

from collections.abc import Mapping
from typing import Any

from telegram.ext import (
    Application,
    BaseHandler,
    CallbackQueryHandler,
    CommandHandler,
    InvalidCallbackData,
)

from .config import SaveFunc, TranslationDict
from .exceptions import MenuConfigError
from .handlers import MenuHandlers, save_parameter, toggle_parameter
from .models import MenuCallback, load_menus
from .storage import ContextUserDataStore, LanguageGetter, UserDataStore


class MenuRegistry:
    """Entry point of the package.

    Example:
        registry = MenuRegistry(MENUS, translations=lang_dict)
        registry.register_with_bot(application)  # /setup opens "main"

    Attributes:
        menus: The loaded ``{menu_id: MenuConfig}``.
        handlers: The MenuHandlers; ``handlers.send_menu`` opens a menu
            from your own code.
    """

    def __init__(
        self,
        menus: Mapping[str, Mapping[str, Any]],
        *,
        translations: TranslationDict | None = None,
        store: UserDataStore | None = None,
        language_getter: LanguageGetter | None = None,
        save_functions: Mapping[str, SaveFunc] | None = None,
        default_language: str = "en",
        root_menu: str = "main",
        command: str = "setup",
    ) -> None:
        """Load and check the menus.

        Args:
            menus: ``{menu_id: MenuConfigDict}``
            translations: ``{translation_key: {language_code: text}}``
            store: Where user values are kept. Default: context.user_data.
            language_getter: Optional hook returning the user's language.
            save_functions: Extra save functions that menus can refer to by
                name in ``save_func``. ``save_parameter`` and
                ``toggle_parameter`` are always available.
            default_language: Used when a translation for the user's
                language is missing.
            root_menu: Menu opened by the command and by ``_root``.
            command: Command that opens the root menu (without "/").

        Raises:
            MenuConfigError: If the menus are invalid.
        """
        self.save_functions: dict[str, SaveFunc] = {
            "save_parameter": save_parameter,
            "toggle_parameter": toggle_parameter,
            **(save_functions or {}),
        }
        self.menus = load_menus(menus, self.save_functions)
        if root_menu not in self.menus:
            raise MenuConfigError(f"Root menu {root_menu!r} is not defined")
        self.command = command
        self.handlers = MenuHandlers(
            self.menus,
            root_menu=root_menu,
            translations=translations or {},
            store=store or ContextUserDataStore(),
            language_getter=language_getter,
            save_functions=self.save_functions,
            default_language=default_language,
        )

    def build_handlers(self) -> list[BaseHandler[Any, Any, Any]]:
        """Return the PTB handlers, if you want to add them yourself.

        The InvalidCallbackData handler catches every expired button of the
        bot, not only menu buttons. Leave it out if you handle those
        yourself.
        """
        return [
            CommandHandler(self.command, self.handlers.send_menu),
            CallbackQueryHandler(self.handlers.on_callback, pattern=MenuCallback),
            CallbackQueryHandler(self.handlers.on_expired, pattern=InvalidCallbackData),
        ]

    def register_with_bot(
        self, application: Application[Any, Any, Any, Any, Any, Any], group: int = 0
    ) -> None:
        """Add the menu handlers to application.

        Raises:
            MenuConfigError: If the application was built without
                ``arbitrary_callback_data(True)``.
        """
        if getattr(application.bot, "callback_data_cache", None) is None:
            raise MenuConfigError(
                "telegram-menu needs arbitrary callback data: build the "
                "application with Application.builder()...."
                "arbitrary_callback_data(True)"
            )
        application.add_handlers(self.build_handlers(), group=group)
