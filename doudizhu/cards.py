from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, List, Optional


SUITS = ["♠", "♥", "♣", "♦"]
RANKS = ["3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2", "JOKER", "JOKER☼"]


def rank_value(rank: str) -> int:
    """Return numeric value for comparing ranks."""
    order = {r: i for i, r in enumerate(RANKS, start=1)}
    return order[rank]


def new_deck() -> List[str]:
    """Create a fresh deck of 54 cards."""
    deck: List[str] = []
    for rank in RANKS[:-2]:
        for suit in SUITS:
            deck.append(f"{rank}{suit}")
    # Two jokers
    deck.append("JOKER")
    deck.append("JOKER☼")
    random.shuffle(deck)
    return deck


def sort_hand(cards: Iterable[str]) -> List[str]:
    return sorted(cards, key=lambda c: rank_value(card_rank(c)))


def card_rank(card: str) -> str:
    if card.startswith("JOKER"):
        return card
    for rank in sorted(RANKS, key=len, reverse=True):
        if card.startswith(rank):
            return rank
    raise ValueError(f"Unknown card: {card}")


class ComboType(str, Enum):
    SINGLE = "single"
    PAIR = "pair"
    TRIO = "trio"
    TRIO_WITH_SINGLE = "trio_single"
    TRIO_WITH_PAIR = "trio_pair"
    STRAIGHT = "straight"
    BOMB = "bomb"


@dataclass
class Combo:
    type: ComboType
    cards: List[str]
    primary_rank: str

    @property
    def rank_value(self) -> int:
        return rank_value(self.primary_rank)


def identify_combo(cards: Iterable[str]) -> Optional[Combo]:
    hand = list(cards)
    if not hand:
        return None
    hand = sort_hand(hand)
    ranks = [card_rank(c) for c in hand]
    unique = sorted(set(ranks), key=rank_value)

    # Joker bomb
    if sorted(hand) == sorted(["JOKER", "JOKER☼"]):
        return Combo(ComboType.BOMB, hand, "JOKER☼")

    # Grouping counts
    counts = {r: ranks.count(r) for r in unique}
    # Bomb (4 of a kind)
    if len(hand) == 4 and any(count == 4 for count in counts.values()):
        primary = next(r for r, c in counts.items() if c == 4)
        return Combo(ComboType.BOMB, hand, primary)

    if len(hand) == 1:
        return Combo(ComboType.SINGLE, hand, ranks[0])

    if len(hand) == 2 and len(unique) == 1:
        return Combo(ComboType.PAIR, hand, ranks[0])

    if len(hand) == 3 and len(unique) == 1:
        return Combo(ComboType.TRIO, hand, ranks[0])

    if len(hand) == 4 and 3 in counts.values():
        primary = next(r for r, c in counts.items() if c == 3)
        return Combo(ComboType.TRIO_WITH_SINGLE, hand, primary)

    if len(hand) == 5 and 3 in counts.values() and 2 in counts.values():
        primary = next(r for r, c in counts.items() if c == 3)
        return Combo(ComboType.TRIO_WITH_PAIR, hand, primary)

    # Straight: 5+ distinct consecutive singles, excluding 2 and jokers
    if len(hand) >= 5 and len(unique) == len(hand):
        if any(r in {"2", "JOKER", "JOKER☼"} for r in ranks):
            return None
        values = [rank_value(r) for r in unique]
        if max(values) - min(values) + 1 == len(values):
            return Combo(ComboType.STRAIGHT, hand, unique[-1])

    return None


def beats(candidate: Combo, current: Combo) -> bool:
    if candidate.type == ComboType.BOMB:
        if current.type != ComboType.BOMB:
            return True
        if len(candidate.cards) != len(current.cards):
            # Joker bomb has 2 cards but beats 4-card bombs; compare by rank_value
            return True
        return candidate.rank_value > current.rank_value
    if current.type == ComboType.BOMB:
        return False
    if candidate.type != current.type:
        return False
    if candidate.type == ComboType.STRAIGHT and len(candidate.cards) != len(current.cards):
        return False
    return candidate.rank_value > current.rank_value


def remove_cards(hand: List[str], cards_to_remove: Iterable[str]) -> None:
    for card in cards_to_remove:
        hand.remove(card)
