import pytest

import h3
import writer


def test_parse_json_plain_and_fenced():
    assert writer.parse_json('{"a": 1}') == {"a": 1}
    assert writer.parse_json('Here you go:\n```json\n{"a": [1, 2]}\n```') == {"a": [1, 2]}


def test_parse_json_repairs_small_slips():
    assert writer.parse_json('{"a": 1, "b": "x",}')["a"] == 1
    assert writer.parse_json("{'a': 'x'}") == {"a": "x"}


def test_parse_json_ignores_thinking_block():
    assert writer.parse_json('<think>{"no": 1}</think>{"yes": 2}') == {"yes": 2}


@pytest.mark.parametrize("bad", ["", "no braces here", "[1, 2, 3]"])
def test_parse_json_rejects_non_objects(bad):
    with pytest.raises(Exception):
        writer.parse_json(bad)


def test_parse_dialogue():
    rows = h3.parse_dialogue('Meera (softly): "मैं ठीक हूँ."\nRaj: चलो')
    assert rows[0][0] == "Meera" and rows[0][1] == "softly"
    assert rows[1][0] == "Raj"


def test_parse_dialogue_rejects_unformatted_line():
    with pytest.raises(RuntimeError):
        h3.parse_dialogue("just words with no speaker")


def test_char_name_and_age():
    assert h3.char_name("Kajal (woman), photo as young adult") == "Kajal"
    assert h3.clean_char("Kajal (woman), photo as young adult") == "Kajal (woman)"
    assert h3.char_age("Charan (man), photo as older") == "older"


def test_say_as():
    assert h3.apply_say_as("वह हँसती है", {"हँसती": "हंसती"}) == "वह हंसती है"
    assert h3.apply_say_as("हँसतीं", {"हँसती": "x"}) == "हँसतीं"  # whole words only
