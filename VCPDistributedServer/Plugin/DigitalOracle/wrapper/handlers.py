"""Command handlers — each maps to a digital-oracle provider method."""
from __future__ import annotations

from digital_oracle import FearGreedProvider


def handle_fear_greed(params: dict) -> object:
    """Fetch CNN Fear & Greed Index.

    Args:
        params: VCP request parameters (unused — fear_greed requires no args)

    Returns:
        FearGreedSnapshot dataclass instance
    """
    _ = params  # no parameters needed
    fg = FearGreedProvider()
    return fg.get_index()