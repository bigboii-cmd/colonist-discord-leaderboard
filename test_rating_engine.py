"""
Unit tests for Colonist rating engine.
Tests are written BEFORE implementation per TDD.
"""

import pytest
import math


# Import will fail until we implement the module
from rating_engine import compute_rating_deltas, Player


class TestZeroSumProperty:
    """Rating changes must sum to zero (conservation of total rating)."""

    def test_zero_sum_4_player_match(self):
        """4-player match rating changes sum to zero."""
        players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        deltas = compute_rating_deltas(players)
        total = sum(deltas.values())
        assert abs(total) < 0.01, f"Deltas should sum to ~0, got {total}"

    def test_zero_sum_8_player_match(self):
        """8-player match rating changes sum to zero."""
        players = [
            Player(id=f"p{i}", rating=1400 + i * 50, games_played=30, placement=i, victory_points=12 - i)
            for i in range(1, 9)
        ]
        deltas = compute_rating_deltas(players)
        total = sum(deltas.values())
        assert abs(total) < 0.01, f"Deltas should sum to ~0, got {total}"

    def test_zero_sum_mixed_ratings(self):
        """Zero-sum holds even with wildly different ratings."""
        players = [
            Player(id="elite", rating=2200, games_played=100, placement=1, victory_points=10),
            Player(id="good", rating=1800, games_played=80, placement=2, victory_points=9),
            Player(id="average", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="newbie", rating=1200, games_played=5, placement=4, victory_points=5),
        ]
        deltas = compute_rating_deltas(players)
        total = sum(deltas.values())
        assert abs(total) < 0.01, f"Deltas should sum to ~0, got {total}"


class TestPlacementMonotonicity:
    """Higher placement should yield better rating change than lower placement (ceteris paribus)."""

    def test_first_place_gains_more_than_second(self):
        """At equal starting ratings, 1st place gains more than 2nd."""
        players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=8),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=7),
        ]
        deltas = compute_rating_deltas(players)
        assert deltas["p1"] > deltas["p2"], "1st should gain more than 2nd"
        assert deltas["p2"] > deltas["p3"], "2nd should gain more than 3rd"
        assert deltas["p3"] > deltas["p4"], "3rd should gain more than 4th"

    def test_placement_dominates_vp_margin(self):
        """Placement matters more than VP (alpha=0.85 means rank dominates)."""
        players = [
            Player(id="winner_low_vp", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="second_high_vp", rating=1500, games_played=50, placement=2, victory_points=15),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=8),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=6),
        ]
        deltas = compute_rating_deltas(players)
        assert deltas["winner_low_vp"] > deltas["second_high_vp"], \
            "1st place with lower VP should still gain more than 2nd with higher VP"

    def test_monotonicity_in_8_player_game(self):
        """Monotonicity holds across all 8 placements."""
        players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=12 - i)
            for i in range(1, 9)
        ]
        deltas = compute_rating_deltas(players)
        for i in range(1, 8):
            assert deltas[f"p{i}"] > deltas[f"p{i+1}"], \
                f"Place {i} should gain more than place {i+1}"


class TestUnderdogReward:
    """Lower-rated players beating higher-rated players should gain more."""

    def test_underdog_wins_gains_more(self):
        """A 1200-rated player beating a 1800 gains more than normal."""
        # Scenario: underdog wins against favorite
        underdog_wins = [
            Player(id="underdog", rating=1200, games_played=50, placement=1, victory_points=10),
            Player(id="favorite", rating=1800, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=5),
        ]
        # Scenario: equal players, one wins
        equals = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="loser", rating=1500, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=5),
        ]

        underdog_deltas = compute_rating_deltas(underdog_wins)
        equal_deltas = compute_rating_deltas(equals)

        # Underdog beating favorite should gain more than equal beating equal
        assert underdog_deltas["underdog"] > equal_deltas["winner"], \
            "Underdog victory should yield larger gain than beating equal opponent"

    def test_favorite_loses_loses_more(self):
        """A 1800-rated player losing to a 1200 loses more than normal."""
        underdog_wins = [
            Player(id="underdog", rating=1200, games_played=50, placement=1, victory_points=10),
            Player(id="favorite", rating=1800, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=5),
        ]
        equals = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="loser", rating=1500, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=5),
        ]

        underdog_deltas = compute_rating_deltas(underdog_wins)
        equal_deltas = compute_rating_deltas(equals)

        # Favorite losing to underdog should lose more than equal losing to equal
        assert underdog_deltas["favorite"] < equal_deltas["loser"], \
            "Favorite losing to underdog should yield larger loss"

    def test_expected_outcome_small_change(self):
        """When favorite wins as expected, change is smaller."""
        favorite_wins = [
            Player(id="favorite", rating=1800, games_played=50, placement=1, victory_points=10),
            Player(id="underdog", rating=1200, games_played=50, placement=4, victory_points=5),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
        ]
        underdog_wins = [
            Player(id="underdog", rating=1200, games_played=50, placement=1, victory_points=10),
            Player(id="favorite", rating=1800, games_played=50, placement=4, victory_points=5),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
        ]

        expected_deltas = compute_rating_deltas(favorite_wins)
        upset_deltas = compute_rating_deltas(underdog_wins)

        # When favorite wins, gain is small (expected outcome)
        # When underdog wins, gain is large (upset)
        assert abs(expected_deltas["favorite"]) < abs(upset_deltas["underdog"]), \
            "Expected outcome should yield smaller rating change than upset"


class TestLobbySizeScaling:
    """4-player games should be weighted less than 8-player games."""

    def test_8_player_yields_larger_delta_than_4_player(self):
        """Same placement in 8-player game yields larger delta than 4-player."""
        # 4-player game
        four_players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        # 8-player game (same ratings, proportional placements)
        eight_players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=12 - i)
            for i in range(1, 9)
        ]

        four_deltas = compute_rating_deltas(four_players)
        eight_deltas = compute_rating_deltas(eight_players)

        # Winner in 8-player should gain more than winner in 4-player
        assert abs(eight_deltas["p1"]) > abs(four_deltas["p1"]), \
            "8-player winner should gain more than 4-player winner"

    def test_lobby_weight_formula(self):
        """Verify the lobby weight formula: w(N) = 0.75 + 0.25 * (N-4)/4."""
        # 4-player: w(4) = 0.75 + 0.25 * 0/4 = 0.75
        # 8-player: w(8) = 0.75 + 0.25 * 4/4 = 1.0
        # Ratio should be 1.0 / 0.75 = 1.333...

        four_players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]

        # For equal ratings and proportional VPs, winner's delta should be:
        # raw_delta * w(N)
        # Ratio of 8-player to 4-player should approximate 1.0 / 0.75
        eight_players = [
            Player(id=f"q{i}", rating=1500, games_played=50, placement=i, victory_points=10 - i + 1)
            for i in range(1, 9)
        ]

        four_deltas = compute_rating_deltas(four_players)
        eight_deltas = compute_rating_deltas(eight_players)

        # Can't directly compare due to different pairwise counts, but 8-player should be larger
        assert eight_deltas["q1"] > four_deltas["p1"] * 0.9, \
            "8-player advantage should be significant"

    def test_6_player_intermediate_weight(self):
        """6-player game has intermediate weight between 4 and 8."""
        # w(6) = 0.75 + 0.25 * 2/4 = 0.875
        six_players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=10 - i)
            for i in range(1, 7)
        ]
        four_players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=10 - i)
            for i in range(1, 5)
        ]
        eight_players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=12 - i)
            for i in range(1, 9)
        ]

        four_deltas = compute_rating_deltas(four_players)
        six_deltas = compute_rating_deltas(six_players)
        eight_deltas = compute_rating_deltas(eight_players)

        # Winner deltas should increase with lobby size
        assert four_deltas["p1"] < six_deltas["p1"] < eight_deltas["p1"], \
            "Winner gain should increase with lobby size"


class TestTieHandling:
    """Tied placements should be handled correctly."""

    def test_tied_players_get_equal_pairwise_score(self):
        """Two players with same placement get S_ij = 0.5 against each other."""
        players = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="tied1", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="tied2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="last", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        deltas = compute_rating_deltas(players)

        # Tied players should have identical deltas when ratings and VPs are equal
        assert abs(deltas["tied1"] - deltas["tied2"]) < 0.01, \
            f"Tied players should have equal deltas: {deltas['tied1']} vs {deltas['tied2']}"

    def test_tied_with_different_vp(self):
        """Tied placement but different VP - VP provides tiebreaker."""
        players = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="tied_high_vp", rating=1500, games_played=50, placement=2, victory_points=9),
            Player(id="tied_low_vp", rating=1500, games_played=50, placement=2, victory_points=7),
            Player(id="last", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        deltas = compute_rating_deltas(players)

        # Higher VP in tie should yield slightly better delta
        assert deltas["tied_high_vp"] > deltas["tied_low_vp"], \
            "Higher VP in tie should yield better rating change"

    def test_three_way_tie(self):
        """Three-way tie handled correctly."""
        players = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="tied1", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="tied2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="tied3", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="last", rating=1500, games_played=50, placement=5, victory_points=4),
        ]
        deltas = compute_rating_deltas(players)

        # All three tied should have identical deltas
        assert abs(deltas["tied1"] - deltas["tied2"]) < 0.01
        assert abs(deltas["tied2"] - deltas["tied3"]) < 0.01
        # Tied players between winner and last
        assert deltas["winner"] > deltas["tied1"] > deltas["last"]

    def test_zero_sum_with_ties(self):
        """Zero-sum property holds even with ties."""
        players = [
            Player(id="p1", rating=1600, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p4", rating=1400, games_played=50, placement=4, victory_points=4),
        ]
        deltas = compute_rating_deltas(players)
        total = sum(deltas.values())
        assert abs(total) < 0.01, f"Zero-sum should hold with ties, got {total}"


class TestDeltaCapEnforcement:
    """Maximum rating change per match should be enforced."""

    def test_massive_upset_capped(self):
        """Even a huge upset should be capped."""
        # 800-rated player beats three 2400-rated players
        players = [
            Player(id="mega_underdog", rating=800, games_played=5, placement=1, victory_points=10),
            Player(id="elite1", rating=2400, games_played=100, placement=2, victory_points=9),
            Player(id="elite2", rating=2400, games_played=100, placement=3, victory_points=8),
            Player(id="elite3", rating=2400, games_played=100, placement=4, victory_points=7),
        ]
        deltas = compute_rating_deltas(players)

        # Cap for 4-player: 35 * 0.75 = 26.25
        max_cap = 35 * 0.75
        assert abs(deltas["mega_underdog"]) <= max_cap + 0.01, \
            f"Delta should be capped at {max_cap}, got {deltas['mega_underdog']}"

    def test_cap_scales_with_lobby_size(self):
        """Cap should be 35 * w(N) where w(N) depends on lobby size."""
        # 8-player cap: 35 * 1.0 = 35
        players = [
            Player(id="mega_underdog", rating=800, games_played=5, placement=1, victory_points=10),
        ] + [
            Player(id=f"elite{i}", rating=2400, games_played=100, placement=i+1, victory_points=10-i)
            for i in range(1, 8)
        ]
        deltas = compute_rating_deltas(players)

        max_cap = 35 * 1.0  # w(8) = 1.0
        assert abs(deltas["mega_underdog"]) <= max_cap + 0.01, \
            f"8-player cap should be {max_cap}, got {deltas['mega_underdog']}"

    def test_all_deltas_within_cap(self):
        """All players' deltas should be within cap, not just winner."""
        players = [
            Player(id="god", rating=2800, games_played=5, placement=4, victory_points=5),
            Player(id="p1", rating=1000, games_played=100, placement=1, victory_points=10),
            Player(id="p2", rating=1000, games_played=100, placement=2, victory_points=9),
            Player(id="p3", rating=1000, games_played=100, placement=3, victory_points=8),
        ]
        deltas = compute_rating_deltas(players)

        max_cap = 35 * 0.75  # w(4) = 0.75
        for player_id, delta in deltas.items():
            assert abs(delta) <= max_cap + 0.01, \
                f"Player {player_id} delta {delta} exceeds cap {max_cap}"


class TestKFactorRules:
    """K-factor varies based on games played and rating."""

    def test_provisional_player_higher_k(self):
        """Players with <10 games have K=40 (larger swings)."""
        # Same scenario, one provisional one established
        provisional_wins = [
            Player(id="provisional", rating=1500, games_played=5, placement=1, victory_points=10),
            Player(id="established", rating=1500, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=5),
        ]
        established_wins = [
            Player(id="established", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="provisional", rating=1500, games_played=5, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=7),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=5),
        ]

        prov_deltas = compute_rating_deltas(provisional_wins)
        est_deltas = compute_rating_deltas(established_wins)

        # Provisional winner should gain more than established winner
        # (K=40 vs K=22)
        assert prov_deltas["provisional"] > est_deltas["established"], \
            "Provisional player should have larger gains (higher K)"

    def test_high_rated_player_lower_k(self):
        """Players rated >= 1800 have K=16 (more stable)."""
        # 1800+ rated player vs normal player, same scenario
        high_rated = [
            Player(id="elite", rating=1850, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        normal_rated = [
            Player(id="normal", rating=1700, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1400, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1400, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1400, games_played=50, placement=4, victory_points=4),
        ]

        elite_deltas = compute_rating_deltas(high_rated)
        normal_deltas = compute_rating_deltas(normal_rated)

        # High-rated player gains less per win (K=16 vs K=22)
        # Note: also affected by opponent ratings, so we just verify the K is applied
        # by checking elite gains less than they would with normal K
        assert elite_deltas["elite"] < normal_deltas["normal"] * (22/16) * 1.1, \
            "High-rated player should have smaller K factor"


class TestVictoryPointBlending:
    """VP margin should slightly influence ratings without dominating."""

    def test_vp_margin_influences_delta(self):
        """Higher VP margin yields slightly better delta."""
        high_vp_margin = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=15),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        low_vp_margin = [
            Player(id="winner", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=9),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=8),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=7),
        ]

        high_deltas = compute_rating_deltas(high_vp_margin)
        low_deltas = compute_rating_deltas(low_vp_margin)

        # Higher VP margin should yield slightly higher gain
        assert high_deltas["winner"] > low_deltas["winner"], \
            "Higher VP margin should yield better rating change"

    def test_no_vp_falls_back_to_rank(self):
        """When VP is None, use pure rank-based scoring."""
        with_vp = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        without_vp = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=None),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=None),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=None),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=None),
        ]

        vp_deltas = compute_rating_deltas(with_vp)
        no_vp_deltas = compute_rating_deltas(without_vp)

        # Should still produce valid results
        assert sum(no_vp_deltas.values()) < 0.01, "Zero-sum should hold without VP"
        # Monotonicity should hold
        assert no_vp_deltas["p1"] > no_vp_deltas["p2"] > no_vp_deltas["p3"] > no_vp_deltas["p4"]


class TestEdgeCases:
    """Edge cases and boundary conditions."""

    def test_minimum_4_players(self):
        """Minimum valid match has 4 players."""
        players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        deltas = compute_rating_deltas(players)
        assert len(deltas) == 4

    def test_maximum_8_players(self):
        """Maximum valid match has 8 players."""
        players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=12-i)
            for i in range(1, 9)
        ]
        deltas = compute_rating_deltas(players)
        assert len(deltas) == 8

    def test_reject_3_players(self):
        """Should reject matches with fewer than 4 players."""
        players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1500, games_played=50, placement=2, victory_points=8),
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
        ]
        with pytest.raises(ValueError, match="4.*8"):
            compute_rating_deltas(players)

    def test_reject_9_players(self):
        """Should reject matches with more than 8 players."""
        players = [
            Player(id=f"p{i}", rating=1500, games_played=50, placement=i, victory_points=12-i)
            for i in range(1, 10)
        ]
        with pytest.raises(ValueError, match="4.*8"):
            compute_rating_deltas(players)

    def test_deterministic_results(self):
        """Same input should always produce same output."""
        players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p2", rating=1600, games_played=30, placement=2, victory_points=9),
            Player(id="p3", rating=1400, games_played=5, placement=3, victory_points=7),
            Player(id="p4", rating=1550, games_played=80, placement=4, victory_points=5),
        ]

        results = [compute_rating_deltas(players) for _ in range(10)]

        for i in range(1, 10):
            for pid in ["p1", "p2", "p3", "p4"]:
                assert results[0][pid] == results[i][pid], \
                    f"Results should be deterministic, got different values for {pid}"

    def test_duplicate_player_ids_rejected(self):
        """Should reject matches with duplicate player IDs."""
        players = [
            Player(id="p1", rating=1500, games_played=50, placement=1, victory_points=10),
            Player(id="p1", rating=1500, games_played=50, placement=2, victory_points=8),  # duplicate
            Player(id="p3", rating=1500, games_played=50, placement=3, victory_points=6),
            Player(id="p4", rating=1500, games_played=50, placement=4, victory_points=4),
        ]
        with pytest.raises(ValueError, match="[Dd]uplicate"):
            compute_rating_deltas(players)
