"""Compose Hybrid around frozen M1 assets and solver construction."""

from apex.control.m1 import factory as m1

from .lite import LiteTracker
from .session import HybridSession


def compose(root, solver_factory, *, config, lite_config, **transport):
    stock = m1.compose(root, solver_factory, **transport)
    lite = LiteTracker(stock.reference, lite_config)
    if not (
        lite_config.min_speed_mps
        <= config.exit_speed
        < config.entry_speed
        < min(lite_config.max_speed_mps, lite_config.max_target_speed_mps)
    ):
        raise ValueError("SWITCH_SPEEDS_OUTSIDE_LITE_ENVELOPE")
    return HybridSession(
        stock.worker,
        stock._tracker,
        stock._eligibility,
        stock.reference,
        lite=lite,
        config=config,
        track_id=stock._transport["track_id"],
        track_hash=stock._transport["track_hash"],
        **transport,
    )
