import argparse
import asyncio
import logging
from pathlib import Path

import pytest

import yrp_ml_house.cli.main as cli_main
from yrp_ml_house.ingestion.yandex.application import ParserRunReport
from yrp_ml_house.ingestion.yandex.client import ClientConfig
from yrp_ml_house.ingestion.yandex.crawler import CrawlerCfg, CrawlResult
from yrp_ml_house.ingestion.yandex.filters import SearchFilters


def test_run_application_rejects_invalid_config() -> None:
    args = argparse.Namespace(
        start_page=0,
        page_count=7,
        delay_min=1.5,
        delay_max=3.5,
        output_dir=Path("output"),
    )
    exit_code = cli_main.run_application(args)

    assert exit_code == 2


def test_run_collection_uses_application_service(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
) -> None:

    client_config = ClientConfig(
        filters=SearchFilters(
            price_max=12_000_000,
            rooms_total=(1, 2),
        )
    )

    config = CrawlerCfg(
        start_page=2,
        page_count=3,
        delay_min_seconds=0,
        delay_max_seconds=0,
    )

    args = argparse.Namespace(
        output_dir=tmp_path,
    )

    report = ParserRunReport(
        crawl_result=CrawlResult(
            pages_collected=3,
            duplicates_skipped=1,
            listings=[],
        ),
        csv_path=tmp_path / "listings.csv",
        json_path=tmp_path / "listings.json",
        manifest_path=tmp_path / "manifest.json",
    )

    received: dict[str, object] = {}

    async def fake_collect_and_export(
        *,
        config: CrawlerCfg,
        client_config: ClientConfig,
        out_dir: Path,
    ) -> ParserRunReport:
        received["client_config"] = client_config
        received["config"] = config
        received["out_dir"] = out_dir
        return report

    monkeypatch.setattr(
        cli_main,
        "collect_and_export",
        fake_collect_and_export,
    )

    with caplog.at_level(logging.INFO):
        exit_code = asyncio.run(cli_main.run_collection(args, config, client_config))

    messages = [record.getMessage() for record in caplog.records]

    assert exit_code == 0
    assert received["config"] == config
    assert received["client_config"] == client_config
    assert received["out_dir"] == tmp_path
    assert any(
        "pages_collected=3 listings=0 duplicates_skipped=1" in message
        for message in messages
    )
    assert any("manifest.json" in message for message in messages)


def test_run_application_preview_does_not_start_collection(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    args = argparse.Namespace(
        start_page=2,
        page_count=3,
        delay_min=0,
        delay_max=0,
        output_dir=tmp_path,
        preview=True,
        price_min=None,
        price_max=None,
        area_min=None,
        area_max=None,
        rooms=(),
    )

    async def fail_run_collection(
        _args: argparse.Namespace,
        _config: CrawlerCfg,
    ) -> int:
        pytest.fail("Run_collection must not be called in preview mode")

    monkeypatch.setattr(
        cli_main,
        "run_collection",
        fail_run_collection,
    )

    exit_code = cli_main.run_application(args)

    assert exit_code == 0


def test_main_passes_interactive_arguments_to_application(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompted_args = argparse.Namespace(source="interactive")
    received: dict[str, argparse.Namespace] = {}

    def fake_prompt_for_args(
        _args: argparse.Namespace,
    ) -> argparse.Namespace:
        return prompted_args

    def fake_run_application(
        args: argparse.Namespace,
    ) -> int:
        received["args"] = args
        return 0

    monkeypatch.setattr(
        cli_main,
        "configure_logging",
        lambda: None,
    )

    monkeypatch.setattr(
        cli_main,
        "show_banner",
        lambda: None,
    )

    monkeypatch.setattr(
        cli_main,
        "prompt_for_args",
        fake_prompt_for_args,
    )

    monkeypatch.setattr(
        cli_main,
        "run_application",
        fake_run_application,
    )

    exit_code = cli_main.main(["--interactive"])

    assert exit_code == 0
    assert received["args"] is prompted_args


def test_main_skips_interactive_prompt_without_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    received: dict[str, argparse.Namespace] = {}

    def fail_prompt_for_args(
        _args: argparse.Namespace,
    ) -> argparse.Namespace:
        pytest.fail("Prompt_for_args must not be called without --interactive")

    def fake_run_application(
        args: argparse.Namespace,
    ) -> int:
        received["args"] = args
        return 0

    monkeypatch.setattr(cli_main, "run_application", lambda: None)
    monkeypatch.setattr(cli_main, "show_banner", lambda: None)
    monkeypatch.setattr(
        cli_main,
        "prompt_for_args",
        fail_prompt_for_args,
    )
    monkeypatch.setattr(
        cli_main,
        "run_application",
        fake_run_application,
    )

    exit_code = cli_main.main(["--preview"])

    assert exit_code == 0
    assert received["args"].interactive is False
    assert received["args"].preview is True
