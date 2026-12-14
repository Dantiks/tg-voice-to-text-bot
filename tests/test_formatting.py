import pytest

from voicebot.formatting import (
    Segment,
    format_timestamp,
    segments_to_srt,
    segments_to_text,
    split_message,
)


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0, "00:00:00,000"),
        (1.5, "00:00:01,500"),
        (61.001, "00:01:01,001"),
        (3600 + 2 * 60 + 3.4567, "01:02:03,457"),
        (-2, "00:00:00,000"),
    ],
)
def test_format_timestamp(seconds, expected):
    assert format_timestamp(seconds) == expected


def test_format_timestamp_vtt_marker():
    assert format_timestamp(1.25, decimal_marker=".") == "00:00:01.250"


def test_segments_to_srt_basic():
    srt = segments_to_srt([Segment(0.0, 2.5, " Салам! "), Segment(2.5, 5.0, "Кандайсың?")])
    assert srt == (
        "1\n00:00:00,000 --> 00:00:02,500\nСалам!\n"
        "\n"
        "2\n00:00:02,500 --> 00:00:05,000\nКандайсың?\n"
    )


def test_segments_to_srt_skips_empty_and_renumbers():
    srt = segments_to_srt([Segment(0, 1, "   "), Segment(1, 2, "one"), Segment(2, 3, ""), Segment(3, 4, "two")])
    assert srt.startswith("1\n00:00:01,000 --> 00:00:02,000\none\n")
    assert "\n2\n00:00:03,000 --> 00:00:04,000\ntwo\n" in srt
    assert "3\n" not in srt


def test_segments_to_srt_fixes_zero_length_cue():
    srt = segments_to_srt([Segment(4.0, 4.0, "x")], min_duration=0.5)
    assert "00:00:04,000 --> 00:00:04,500" in srt


def test_segments_to_srt_collapses_whitespace():
    assert "a b c" in segments_to_srt([Segment(0, 1, "a\n  b\tc")])


def test_segments_to_srt_empty():
    assert segments_to_srt([]) == ""


def test_segments_to_text():
    assert segments_to_text([Segment(0, 1, " hello "), Segment(1, 2, " "), Segment(2, 3, "world")]) == "hello world"


def test_split_message_respects_limit_and_words():
    text = "word " * 50
    chunks = split_message(text, limit=22)
    assert all(len(c) <= 22 for c in chunks)
    assert " ".join(chunks).split() == text.split()


def test_split_message_hard_cut_without_spaces():
    assert split_message("a" * 10, limit=4) == ["aaaa", "aaaa", "aa"]


def test_split_message_short_and_empty():
    assert split_message("hi") == ["hi"]
    assert split_message("   ") == []
