from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .cards import Combo, ComboType, beats, card_rank, identify_combo, new_deck, remove_cards, sort_hand


def find_straights(hand: List[str]) -> List[Combo]:
    values = {}
    for card in hand:
        r = card_rank(card)
        if r in {"2", "JOKER", "JOKER☼"}:
            continue
        values.setdefault(r, card)
    ordered = sorted(values.keys(), key=lambda r: identify_combo([f"{r}♠"]).rank_value)  # type: ignore[arg-type]
    combos: List[Combo] = []
    buffer: List[str] = []
    last_value = None
    for r in ordered:
        combo_value = identify_combo([f"{r}♠"]).rank_value  # type: ignore[arg-type]
        if last_value is not None and combo_value != last_value + 1:
            if len(buffer) >= 5:
                combos.append(Combo(ComboType.STRAIGHT, buffer.copy(), card_rank(buffer[-1])))
            buffer = []
        buffer.append(values[r])
        last_value = combo_value
    if len(buffer) >= 5:
        combos.append(Combo(ComboType.STRAIGHT, buffer.copy(), card_rank(buffer[-1])))
    return combos


@dataclass
class Player:
    name: str
    hand: List[str]

    def play_cards(self, cards: List[str]) -> None:
        remove_cards(self.hand, cards)


class AIPlayer(Player):
    def choose_landlord_score(self) -> int:
        high_cards = sum(1 for c in self.hand if card_rank(c) in {"A", "2", "JOKER", "JOKER☼"})
        groups = {}
        for card in self.hand:
            r = card_rank(card)
            groups[r] = groups.get(r, 0) + 1
        triples = sum(1 for v in groups.values() if v >= 3)
        pairs = sum(1 for v in groups.values() if v == 2)
        return high_cards + triples * 2 + pairs

    def choose_play(self, current: Optional[Combo]) -> Optional[List[str]]:
        candidates = self._possible_combos()
        valid: List[Combo] = []
        for combo in candidates:
            if current is None or beats(combo, current):
                valid.append(combo)
        if not valid:
            return None
        best = sorted(valid, key=lambda c: (c.type != ComboType.BOMB, c.rank_value, len(c.cards)))[0]
        return best.cards

    def _possible_combos(self) -> List[Combo]:
        combos: List[Combo] = []
        by_rank = {}
        for card in self.hand:
            by_rank.setdefault(card_rank(card), []).append(card)
        for cards in by_rank.values():
            sorted_cards = sort_hand(cards)
            combos.append(Combo(ComboType.SINGLE, [sorted_cards[0]], card_rank(sorted_cards[0])))
            if len(sorted_cards) >= 2:
                combos.append(Combo(ComboType.PAIR, sorted_cards[:2], card_rank(sorted_cards[0])))
            if len(sorted_cards) >= 3:
                combos.append(Combo(ComboType.TRIO, sorted_cards[:3], card_rank(sorted_cards[0])))
            if len(sorted_cards) == 4:
                combos.append(Combo(ComboType.BOMB, sorted_cards[:4], card_rank(sorted_cards[0])))
        combos.extend(find_straights(self.hand))
        return combos


def deal_game(auto: bool = False) -> tuple[List[Player], Player]:
    deck = new_deck()
    human_class: type[Player] = AIPlayer if auto else Player
    players: List[Player] = [AIPlayer("农民A", deck[0:17]), AIPlayer("农民B", deck[17:34]), human_class("你", deck[34:51])]
    kitty = deck[51:]

    bids = {}
    for player in players:
        if isinstance(player, AIPlayer):
            bids[player.name] = player.choose_landlord_score()
        else:
            human_bid_input = input("是否抢地主? 输入 y 抢地主，其他键放弃: ").strip().lower()
            bids["你"] = 99 if human_bid_input == "y" else 0
            break

    landlord_name = max(bids, key=bids.get)
    landlord = next(p for p in players if p.name == landlord_name)
    landlord.hand.extend(kitty)
    landlord.hand = sort_hand(landlord.hand)

    if landlord is players[1]:
        players = [players[1], players[2], players[0]]
    elif landlord is players[2]:
        players = [players[2], players[0], players[1]]
    return players, landlord


def next_player(index: int) -> int:
    return (index + 1) % 3


def prompt_for_cards(hand: List[str]) -> Optional[List[str]]:
    while True:
        print("你的手牌:", " ".join(hand))
        raw = input("输入要出的牌，以空格分隔（输入 pass 跳过）: ").strip()
        if raw.lower() == "pass":
            return None
        selected = raw.split()
        if all(card in hand for card in selected):
            combo = identify_combo(selected)
            if combo:
                return combo.cards
        print("牌型不合法，请重新输入。")


def play(auto: bool = False) -> None:
    players, landlord = deal_game(auto=auto)
    print(f"地主: {landlord.name}")
    turn = 0
    current_combo: Optional[Combo] = None
    passes_in_row = 0

    while True:
        player = players[turn]
        print("\n当前出牌:", format_combo(current_combo))
        if isinstance(player, AIPlayer):
            play_cards = player.choose_play(current_combo)
            if play_cards:
                combo = identify_combo(play_cards)
                assert combo
                current_combo = combo
                player.play_cards(play_cards)
                passes_in_row = 0
                print(f"{player.name} 出牌: {' '.join(play_cards)}")
            else:
                passes_in_row += 1
                print(f"{player.name} 选择跳过。")
        else:
            choice = prompt_for_cards(player.hand)
            if choice is None:
                passes_in_row += 1
            else:
                combo = identify_combo(choice)
                if current_combo and not beats(combo, current_combo):
                    print("当前牌型无法压制，请重新选择。")
                    continue
                current_combo = combo
                player.play_cards(choice)
                passes_in_row = 0
            if choice:
                print(f"你出牌: {' '.join(choice)}")
            else:
                print("你选择跳过。")

        if not player.hand:
            winner = "地主" if player is landlord else "农民"
            print(f"\n{player.name} ({winner}) 胜利！")
            break

        if passes_in_row >= 2:
            current_combo = None
            passes_in_row = 0
        turn = next_player(turn)


def format_combo(combo: Optional[Combo]) -> str:
    if combo is None:
        return "暂无"
    human_readable = {
        ComboType.SINGLE: "单牌",
        ComboType.PAIR: "对子",
        ComboType.TRIO: "三张",
        ComboType.TRIO_WITH_SINGLE: "三带一",
        ComboType.TRIO_WITH_PAIR: "三带二",
        ComboType.STRAIGHT: "顺子",
        ComboType.BOMB: "炸弹",
    }
    return f"{human_readable[combo.type]}: {' '.join(combo.cards)}"
