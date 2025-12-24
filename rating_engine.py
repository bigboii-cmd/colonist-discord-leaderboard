"""
Colonist Rating Engine

A pairwise Elo-based rating system for Colonist matches.
Designed for 4-8 player games with victory point blending.

No external dependencies beyond math.
"""

import math
from dataclasses import dataclass
from typing import Optional


@dataclass
class Player:
    """A player in a rated match."""
    id: str
    rating: float
    games_played: int
    placement: int  # 1 = best (winner)
    victory_points: Optional[int] = None


# Constants
VP_MARGIN_SCALE = 3  # m parameter for tanh scaling
RANK_WEIGHT = 0.85  # alpha - weight of rank vs VP in blended score
MIN_PLAYERS = 4
MAX_PLAYERS = 8
DELTA_CAP_BASE = 35  # Maximum delta before lobby weighting


def _get_k_factor(player: Player) -> float:
    """
    Determine K-factor based on player's experience and rating.

    K-factor rules:
    - games_played < 10: K = 40 (provisional)
    - rating >= 1800: K = 16 (high-rated stability)
    - otherwise: K = 22
    """
    if player.games_played < 10:
        return 40.0
    if player.rating >= 1800:
        return 16.0
    return 22.0


def _lobby_weight(n: int) -> float:
    """
    Calculate lobby size weight.

    w(N) = 0.75 + 0.25 * (N - 4) / 4

    - 4 players: w = 0.75
    - 8 players: w = 1.0
    """
    return 0.75 + 0.25 * (n - 4) / 4


def _expected_score(rating_i: float, rating_j: float) -> float:
    """
    Calculate expected score for player i against player j.

    E_ij = 1 / (1 + 10^((R_j - R_i) / 400))
    """
    return 1.0 / (1.0 + math.pow(10, (rating_j - rating_i) / 400.0))


def _rank_score(placement_i: int, placement_j: int) -> float:
    """
    Calculate rank-based actual score.

    S_ij = 1 if i placed higher (lower number) than j
    S_ij = 0 if i placed lower (higher number) than j
    S_ij = 0.5 if tied
    """
    if placement_i < placement_j:
        return 1.0
    elif placement_i > placement_j:
        return 0.0
    else:
        return 0.5


def _vp_score(vp_i: Optional[int], vp_j: Optional[int]) -> Optional[float]:
    """
    Calculate VP margin-based score.

    S*_ij = 0.5 + 0.5 * tanh((VP_i - VP_j) / m)

    Returns None if either VP is unavailable.
    """
    if vp_i is None or vp_j is None:
        return None
    return 0.5 + 0.5 * math.tanh((vp_i - vp_j) / VP_MARGIN_SCALE)


def _blended_score(player_i: Player, player_j: Player) -> float:
    """
    Calculate blended score combining rank and VP.

    S^blend_ij = alpha * S_ij + (1 - alpha) * S*_ij

    If VP unavailable, fall back to pure rank score.
    """
    rank = _rank_score(player_i.placement, player_j.placement)
    vp = _vp_score(player_i.victory_points, player_j.victory_points)

    if vp is None:
        return rank

    return RANK_WEIGHT * rank + (1 - RANK_WEIGHT) * vp


def compute_rating_deltas(players: list[Player]) -> dict[str, float]:
    """
    Compute rating changes for all players in a match.

    Args:
        players: List of Player objects with their match results.
                 Must have 4-8 players with unique IDs.

    Returns:
        Dictionary mapping player ID to rating delta.

    Raises:
        ValueError: If player count is outside 4-8 range or duplicate IDs exist.
    """
    n = len(players)

    # Validate player count
    if n < MIN_PLAYERS or n > MAX_PLAYERS:
        raise ValueError(f"Match must have {MIN_PLAYERS}-{MAX_PLAYERS} players, got {n}")

    # Validate unique IDs
    ids = [p.id for p in players]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate player IDs detected")

    # Calculate lobby weight
    w = _lobby_weight(n)

    # Calculate raw deltas for each player
    raw_deltas: dict[str, float] = {}

    for i, player_i in enumerate(players):
        k_i = _get_k_factor(player_i)

        # Sum pairwise contributions
        delta_sum = 0.0
        for j, player_j in enumerate(players):
            if i == j:
                continue

            expected = _expected_score(player_i.rating, player_j.rating)
            actual = _blended_score(player_i, player_j)
            delta_sum += (actual - expected)

        # Raw delta with K-factor normalized by opponent count
        raw_delta = (k_i / (n - 1)) * delta_sum
        raw_deltas[player_i.id] = raw_delta

    # Apply lobby weight
    weighted_deltas = {pid: w * delta for pid, delta in raw_deltas.items()}

    # Apply delta cap: |delta_i| <= 35 * w(N)
    max_delta = DELTA_CAP_BASE * w
    capped_deltas = {}
    for pid, delta in weighted_deltas.items():
        if delta > max_delta:
            capped_deltas[pid] = max_delta
        elif delta < -max_delta:
            capped_deltas[pid] = -max_delta
        else:
            capped_deltas[pid] = delta

    # Apply drift correction for zero-sum
    total = sum(capped_deltas.values())
    correction = total / n
    final_deltas = {pid: delta - correction for pid, delta in capped_deltas.items()}

    return final_deltas
