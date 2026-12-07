from computational_linguistics.poetry import (
    analyze_rhyme_scheme,
    identify_meter,
    poem_to_dict,
)


def test_poem_to_dict_skips_blank_lines():
    poem = poem_to_dict("First line\n\nSecond line\n")
    assert poem == {1: "First line", 2: "Second line"}


def test_identify_meter_recognizes_feet():
    assert identify_meter([0, 1]) == ["Iamb"]
    assert identify_meter([1, 0]) == ["Trochee"]
    assert identify_meter([0, 0, 1]) == ["Anapest"]
    assert identify_meter([1, 0, 0]) == ["Dactyl"]


def test_rhyme_scheme_assigns_repeated_end_words():
    poem = poem_to_dict("A cat\nA bat\nA fish\nA dish")
    rhyme, scheme = analyze_rhyme_scheme(poem)
    assert rhyme == {1: "A", 2: "A", 3: "B", 4: "B"}
    assert scheme == ["AABB"]
