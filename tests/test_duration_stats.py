from scripts.duration_stats import average_seconds


def test_average_seconds():
    assert average_seconds([1.0, 2.0, 3.0]) == 2.0
