"""The settings menu of examples/menu.py, rebuilt with telegram-menu.

Run from the examples folder:

    TELEGRAM_TOKEN=... uv run python basic_usage.py

Then send /setup to the bot.
"""

import os

from language import lang_dict
from telegram.ext import Application, PicklePersistence

from telegram_menu import ButtonConfigDict, MenuConfigDict, MenuRegistry

BACK: ButtonConfigDict = {"translation_key": "button_back", "target_menu": "_back"}


def choice(value: str | int, translation_key: str = "") -> ButtonConfigDict:
    """A button that saves value; without a translation key value is the text."""
    if translation_key:
        return {"translation_key": translation_key, "action": "select", "value": value}
    return {"text": f"{value}:00", "action": "select", "value": value}


MENUS: dict[str, MenuConfigDict] = {
    "main": {
        "title_key": "heading_main",
        "layout": [
            [{"translation_key": "button_language", "target_menu": "language"}],
            [
                {
                    "translation_key": "button_nodification",
                    "target_menu": "notification_type",
                }
            ],
            [{"translation_key": "button_timeframe", "target_menu": "time_extend"}],
            [{"translation_key": "button_close", "target_menu": "_close"}],
        ],
    },
    "language": {
        "title_key": "heading_language",
        "parameter": "language",
        "show_settings": True,
        "parent_menu": "main",
        "layout": [
            [choice("DE", "button_ger")],
            [choice("EN", "button_eng")],
            [choice("FR", "button_fre")],
            [BACK],
        ],
    },
    "notification_type": {
        "title_key": "heading_nodification",
        "parameter": "info_type",
        "show_settings": True,
        "parent_menu": "main",
        "layout": [
            [{"translation_key": "button_daily", "target_menu": "delivery_hour"}],
            [{"translation_key": "button_event", "target_menu": "event_type"}],
            [choice("none", "button_none")],
            [BACK],
        ],
    },
    "delivery_hour": {
        "title_key": "heading_delivery",
        "parameter": "delivery_hour",
        "show_settings": True,
        "parent_menu": "notification_type",
        "additional_setup": {"info_type": "daily", "event_type": ""},
        "layout": [
            [choice(8), choice(18)],
            [choice(10), choice(20)],
            [choice(12), choice(22)],
            [BACK],
        ],
    },
    "event_type": {
        "title_key": "heading_event_type",
        "parameter": "event_type",
        "show_settings": True,
        "parent_menu": "notification_type",
        "additional_setup": {"info_type": "event", "delivery_hour": ""},
        "layout": [
            [choice("low", "button_low_re")],
            [choice("high", "button_high_re")],
            [BACK],
        ],
    },
    "time_extend": {
        "title_key": "heading_time_extend",
        "parameter": "time_extend",
        "show_settings": True,
        "parent_menu": "main",
        "layout": [
            [
                choice(1, "button_one_day"),
                choice(2, "button_two_days"),
                choice(3, "button_three_days"),
            ],
            [BACK],
        ],
    },
}


def main() -> None:
    """Start the bot."""
    application = (
        Application.builder()
        .token(os.environ["TELEGRAM_TOKEN"])
        .arbitrary_callback_data(True)
        .persistence(PicklePersistence(filepath="bot.pickle"))
        .build()
    )
    registry = MenuRegistry(MENUS, translations=lang_dict, default_language="EN")
    registry.register_with_bot(application)
    application.run_polling()


if __name__ == "__main__":
    main()
