import argparse
from pathlib import Path

import pytest

import yrp_ml_house.cli.arguments as cli_arguments
from yrp_ml_house.cli.arguments import (
    build_client_config,
    build_crawler_config,
    parse_args,
)


def test_build_crawler_config_maps_cli_arguments() -> None:
    args = argparse.Namespace(
        start_page=4,
        page_count=7,
        delay_min=0.5,
        delay_max=1.25,
        output_dir=Path("output"),
    )

    config = build_crawler_config(args)

    assert config.start_page == 4
    assert config.page_count == 7
    assert config.delay_min_seconds == 0.5
    assert config.delay_max_seconds == 1.25


def test_parse_args_reads_cli_arguments() -> None:
    args = parse_args(
        [
            "--start-page",
            "3",
            "--page-count",
            "5",
            "--delay-min",
            "0.5",
            "--delay-max",
            "1.75",
            "--output-dir",
            "custom-output",
        ]
    )

    assert args.start_page == 3
    assert args.page_count == 5
    assert args.delay_min == 0.5
    assert args.delay_max == 1.75
    assert args.output_dir == Path("custom-output")


def test_parse_args_reads_mode_flags() -> None:
    args = parse_args(
        [
            "--interactive",
            "--preview",
        ]
    )

    assert args.interactive is True
    assert args.preview is True


def test_prompt_for_args_reads_interactive_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    integer_answers = iter([4, 7])
    float_answers = iter([0.5, 1.25])

    text_answers = iter(
        [
            "custom-output",
            "8000000",
            "12000000",
            "45.0",
            "90.5",
            "1, 2",
        ]
    )

    monkeypatch.setattr(
        cli_arguments.IntPrompt,
        "ask",
        lambda *_args, **_kwargs: next(integer_answers),
    )
    monkeypatch.setattr(
        cli_arguments.FloatPrompt,
        "ask",
        lambda *_args, **_kwargs: next(float_answers),
    )
    monkeypatch.setattr(
        cli_arguments.Prompt,
        "ask",
        lambda *_args, **_kwargs: next(text_answers),
    )

    args = argparse.Namespace(
        start_page=1,
        page_count=1,
        delay_min=1.5,
        delay_max=3.5,
        price_min=None,
        price_max=None,
        area_min=None,
        area_max=None,
        rooms=(),
        output_dir=Path("output"),
    )

    result = cli_arguments.prompt_for_args(args)

    assert result is args
    assert result.start_page == 4
    assert result.page_count == 7
    assert result.delay_min == 0.5
    assert result.delay_max == 1.25
    assert result.output_dir == Path("custom-output")
    assert result.price_min == 8_000_000
    assert result.price_max == 12_000_000
    assert result.area_min == 45.0
    assert result.area_max == 90.5
    assert result.rooms == [1, 2]


def test_build_config_maps_search_filters() -> None:
    args = argparse.Namespace(
        price_min=8000000,
        price_max=12000000,
        area_min=45.0,
        area_max=90.5,
        rooms=[1, 2],
    )

    config = build_client_config(args)

    assert config.filters.price_min == 8000000
    assert config.filters.price_max == 12000000
    assert config.filters.area_min == 45.0
    assert config.filters.area_max == 90.5
    assert config.filters.rooms_total == (1, 2)
