from argparse import Namespace

import pytest

from plotting.render import expand_render_requests


@pytest.fixture
def args():
    return Namespace(
        years=None,
        year=None,
        name=None,
    )


def test_single_request(args):
    requests = list(expand_render_requests(args))

    assert len(requests) == 1
    assert requests[0] is args


def test_inclusive_year_range(args):
    args.years = [2023, 2026]

    requests = list(expand_render_requests(args))

    assert [r.year for r in requests] == [
        2023,
        2024,
        2025,
        2026,
    ]


def test_single_year_range(args):
    args.years = [2026, 2026]

    requests = list(expand_render_requests(args))

    assert len(requests) == 1
    assert requests[0].year == 2026


def test_custom_batch_names(args):
    args.years = [2025, 2026]
    args.name = "Germany"

    requests = list(expand_render_requests(args))

    assert [r.name for r in requests] == [
        "Germany_2025",
        "Germany_2026",
    ]


def test_original_arguments_unchanged(args):
    args.years = [2024, 2026]

    list(expand_render_requests(args))

    assert args.year is None
    assert args.years == [2024, 2026]