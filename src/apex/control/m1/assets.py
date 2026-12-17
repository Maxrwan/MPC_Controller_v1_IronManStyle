"""Locate immutable assets in the standalone APEX Control installation."""

from pathlib import Path


def installed_assets():
    return Path(__file__).with_name("assets")
