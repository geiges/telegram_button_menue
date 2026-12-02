"""Tests for load_menus validation and translate."""

import pytest

from telegram_menu import ButtonAction, MenuConfigError
from telegram_menu.handlers import save_parameter
from telegram_menu.models import button_key, load_menus, translate

from .conftest import TRANSLATIONS, make_menus

SAVE = {"save_parameter": save_parameter}


def load(menus):
    return load_menus(menus, SAVE)


def test_load_valid_menus():
    menus = load(make_menus())
    button = menus["language"].layout[0][0]
    assert button.action is ButtonAction.SELECT
    assert button.value == "de"
    assert menus["language"].menu_id == "language"
    assert menus["main"].button_at(2, 0).target_menu == "_close"
    assert menus["main"].button_at(5, 0) is None
    assert menus["main"].button_at(0, 3) is None


def main_with(button=None, **menu):
    layout = [[button]] if button is not None else []
    return {"main": {"title": "x", "layout": layout, **menu}}


@pytest.mark.parametrize(
    ("menus", "message"),
    [
        ({}, "non-empty"),
        ({"main": []}, "must be a dict"),
        (main_with(colour="red"), "unknown key"),
        ({"main": {"layout": [{"text": "x"}]}}, "list of rows"),
        (main_with("x"), "must be a dict"),
        (main_with({"text": "x", "target": "main"}), "unknown key"),
        (main_with({"target_menu": "main"}), "'text' or 'translation_key'"),
        (main_with({"text": "x", "action": "jump"}), "unknown action"),
        (main_with({"text": "x", "visible": True, "target_menu": "main"}), "visible"),
        (main_with({"text": "x", "target_menu": "nowhere"}), "unknown target_menu"),
        (main_with({"text": "x"}), "needs a 'target_menu'"),
        (main_with({"text": "x", "action": "toggle"}), "needs a 'parameter'"),
        (main_with({"text": "x", "action": "select", "parameter": "p"}), "'value'"),
        (main_with(parent_menu="nowhere"), "unknown parent_menu"),
        (main_with(save_func="nope"), "unknown save_func"),
        (main_with(save_func=42), "'save_func' must be"),
        (main_with(show_settings=True), "'show_settings' needs"),
        (main_with(title=5), "'title' must be a string"),
        (main_with(title_func="x"), "'title_func' must be a function"),
        (main_with({"text": 5, "target_menu": "main"}), "'text' must be a string"),
        (main_with(additional_setup=[1]), "'additional_setup' must be a dict"),
        (main_with(image_path="/no/such.png"), "is not a file"),
    ],
)
def test_invalid_menus(menus, message):
    with pytest.raises(MenuConfigError, match=message):
        load(menus)


def test_error_names_the_button():
    with pytest.raises(MenuConfigError, match=r"menu 'main', button \[0\]\[0\]"):
        load(main_with({"text": "x"}))


def test_special_targets_and_menu_parameter_are_valid():
    menus = main_with(
        {"text": "x", "action": "select", "value": 1, "target_menu": "_root"},
        parameter="p",
        save_func=lambda ctx: None,
    )
    assert load(menus)["main"].layout[0][0].target_menu == "_root"


def test_translate():
    assert translate(TRANSLATIONS, "button_back", "de", "en") == "Zurück"
    assert translate(TRANSLATIONS, "button_back", "fr", "en") == "Back"
    assert translate(TRANSLATIONS, "missing", "de", "en") == "missing"


def test_button_key_is_stable_and_changes_with_the_button():
    menus = load(make_menus())
    first, second = menus["language"].layout[0]
    assert button_key(first) == button_key(load(make_menus())["language"].layout[0][0])
    assert button_key(first) != button_key(second)
