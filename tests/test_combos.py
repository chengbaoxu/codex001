from doudizhu.cards import ComboType, beats, identify_combo


def test_basic_combos():
    assert identify_combo(["3♠"]).type == ComboType.SINGLE
    assert identify_combo(["4♠", "4♥"]).type == ComboType.PAIR
    assert identify_combo(["5♠", "5♥", "5♣"]).type == ComboType.TRIO
    assert identify_combo(["6♠", "6♥", "6♣", "7♦"]).type == ComboType.TRIO_WITH_SINGLE
    assert identify_combo(["7♠", "7♥", "7♣", "8♦", "8♠"]).type == ComboType.TRIO_WITH_PAIR


def test_bombs_and_straight():
    assert identify_combo(["9♠", "9♥", "9♣", "9♦"]).type == ComboType.BOMB
    assert identify_combo(["JOKER", "JOKER☼"]).type == ComboType.BOMB
    straight = identify_combo(["3♠", "4♥", "5♣", "6♦", "7♠"])
    assert straight is not None and straight.type == ComboType.STRAIGHT


def test_beats_rules():
    current = identify_combo(["5♠"])
    assert current
    bigger = identify_combo(["6♠"])
    assert bigger and beats(bigger, current)

    bomb = identify_combo(["8♠", "8♥", "8♣", "8♦"])
    assert bomb and beats(bomb, current)

    straight_small = identify_combo(["3♠", "4♥", "5♣", "6♦", "7♠"])
    straight_big = identify_combo(["4♠", "5♥", "6♣", "7♦", "8♠"])
    assert straight_small and straight_big
    assert beats(straight_big, straight_small)
