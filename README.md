# telegram-menu

Build multi-level inline button menus for
[python-telegram-bot](https://python-telegram-bot.org) (v22) from one Python dict.
The package handles navigation, saving user choices, translations and "back"
buttons.

Status: alpha (0.1.0).

## Installation

```bash
uv add git+<repository-url>   # not on PyPI yet
```

This installs `python-telegram-bot[callback-data]`.

## Quick start

```python
import os

from telegram.ext import Application, PicklePersistence
from telegram_menu import MenuRegistry

MENUS = {
    "main": {
        "title": "Settings",
        "layout": [
            [{"text": "Language", "target_menu": "language"}],
            [{"text": "Alerts on/off", "action": "toggle", "parameter": "alerts"}],
            [{"text": "Close", "target_menu": "_close"}],
        ],
    },
    "language": {
        "title": "Choose your language",
        "parameter": "language",
        "show_settings": True,          # shows "(selected: de)" under the title
        "parent_menu": "main",
        "layout": [
            [
                {"text": "Deutsch", "action": "select", "value": "de"},
                {"text": "English", "action": "select", "value": "en"},
            ],
            [{"text": "Back", "target_menu": "_back"}],
        ],
    },
}

application = (
    Application.builder()
    .token(os.environ["TELEGRAM_TOKEN"])
    .arbitrary_callback_data(True)                      # required
    .persistence(PicklePersistence(filepath="bot.pickle"))  # optional
    .build()
)
MenuRegistry(MENUS).register_with_bot(application)  # /setup opens "main"
application.run_polling()
```

Pressing "Deutsch" stores `context.user_data["language"] = "de"` and shows the
menu again. Every menu text from then on uses German translations.

A longer example is in [`examples/basic_usage.py`](examples/basic_usage.py).

## The menu dict

`{menu_id: menu}`. All keys are optional except where noted. Typos and broken
links raise `MenuConfigError` when `MenuRegistry` is created.

**Menu keys**

| Key | Meaning |
|---|---|
| `title` / `title_key` | Text, or translation key, shown above the buttons. Telegram HTML: write `&amp;` and `&lt;` for a literal `&` and `<`. |
| `title_func` | `f(update, context, store) -> str` (sync or async), called on every render. Wins over `title` / `title_key`; `show_settings` is still appended. It runs before the buttons' `visible` functions. |
| `layout` | List of rows; each row is a list of buttons. |
| `parameter` | Name of the value that this menu's select/toggle buttons save. |
| `save_func` | How a `select` value is saved: the name of a registered function, or the function itself. Default `save_parameter`. |
| `show_settings` | Show the current value of `parameter` under the title. |
| `additional_setup` | Extra key/values saved together with every select/toggle. |
| `parent_menu` | Where `_back` goes. Default: the root menu. |
| `image_path` | Send the menu as a photo, with the title as caption (max. 1024 characters). |

**Button keys**

| Key | Meaning |
|---|---|
| `text` / `translation_key` | The label (one of them is required). |
| `action` | `"navigate"` (default), `"select"` or `"toggle"`. |
| `target_menu` | Menu to show after the press, or `_back`, `_root`, `_close`. Required for navigate. Select/toggle show the same menu again if it is not set. |
| `value` | What a `select` button saves (required for select). |
| `parameter` | Overrides the menu's `parameter` for this button. |
| `visible` | `f(update, context, store) -> bool` (sync or async). The button is only shown, and can only be pressed, when it returns True. |
| `show_para` | Append the user's current value of this parameter, e.g. `Language (de)`. |

`toggle` flips a bool, or switches between `"yes"` and `"no"`. An unset
parameter becomes `"yes"`.

Annotate your dict with `dict[str, MenuConfigDict]` to get these keys checked
by your editor or mypy.

A live status title with a Refresh button: a navigate button whose
`target_menu` is the menu itself renders it again, calling `title_func` anew.

```python
async def status_title(update, context, store):
    temp = await read_sensor()  # your own code
    return f"<b>Status</b>\nTemperature: {temp} °C"

MENUS = {
    "status": {
        "title_func": status_title,
        "layout": [
            [{"text": "Refresh", "target_menu": "status"}],
            [{"text": "Close", "target_menu": "_close"}],
        ],
    },
}
```

## Translations

```python
translations = {"heading_main": {"en": "Main menu", "de": "Hauptmenü"}}
MenuRegistry(MENUS, translations=translations, default_language="en")
```

The language is chosen in this order:

1. the `language_getter` hook, if you pass one
2. the `language` value the user selected in a menu
3. the language of the user's Telegram app
4. `default_language`

Language codes are matched without regard to case. A missing translation
falls back to `default_language`, and then to the key itself. The word
"selected" in `show_settings` can be translated with the key `"selected"`.

## Custom save functions and storage

```python
from telegram_menu import SaveContext

async def save_to_db(ctx: SaveContext) -> None:
    await db.update(ctx.update.effective_user.id, {ctx.parameter: ctx.value})

MenuRegistry(MENUS, save_functions={"db": save_to_db})  # menu: "save_func": "db"
```

User values live in `context.user_data` by default. To use your own database
everywhere, pass `store=` an object with two async methods
`get(update, context, key, default=None)` and `save(update, context, data)`.
See `UserDataStore`.

## Opening a menu from your own code

```python
await registry.handlers.send_menu(update, context, "language")
```

## How button presses work

Each button carries a small `MenuCallback(menu_id, row, col)` object.
PTB's [arbitrary callback data](https://docs.python-telegram-bot.org/en/stable/telegram.ext.callbackdatacache.html)
keeps that object on the server, and Telegram only gets a random id. On a
press, the handler looks the button up in your menu dict. So there is no
64-byte limit, and clients cannot send made-up values.

Other safety checks:

- **Changed menu dict:** each button also stores a fingerprint. If you change
  the menu dict and restart, an old button that now points at a different
  button counts as expired. It doesn't trigger the new button.
- **Group chats:** only the user a menu was opened for can press its buttons.
  Presses by other users are ignored.

PTB keeps up to 1024 menu screens (across all users) in memory. When a menu
is replaced, its old keyboard is dropped from that memory. Without
persistence, the memory is lost when the bot restarts. A press on a button
PTB no longer knows shows the root menu again. That expired-button handler also catches expired buttons
from your own code. If you don't want that, register the handlers yourself
with `registry.build_handlers()`.

## Development

```bash
uv sync --extra dev
uv run pytest
uv run ruff format --check . && uv run ruff check .
uv run mypy src
```

## License

MIT
