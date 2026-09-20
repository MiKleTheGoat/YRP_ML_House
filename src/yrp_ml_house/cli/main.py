import argparse
import asyncio
import logging
from collections.abc import Sequence

from pydantic import ValidationError

from yrp_ml_house.cli.arguments import (
    build_client_config,
    build_crawler_config,
    parse_args,
    prompt_for_args,
)
from yrp_ml_house.cli.presentation import (
    show_banner,
    show_collection_config,
    show_config_error,
)
from yrp_ml_house.ingestion.yandex.application import collect_and_export
from yrp_ml_house.ingestion.yandex.client import ClientConfig
from yrp_ml_house.ingestion.yandex.crawler import CrawlerCfg

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


async def run_collection(
    args: argparse.Namespace,
    crawler_config: CrawlerCfg,
    client_config: ClientConfig,
) -> int:
    logger.info(
        (
            "Run crawler: start_page=%d page_count=%d "
            "delay_min_seconds=%.1f delay_max_seconds=%.1f"
        ),
        crawler_config.start_page,
        crawler_config.page_count,
        crawler_config.delay_min_seconds,
        crawler_config.delay_max_seconds,
    )

    report = await collect_and_export(
        config=crawler_config,
        client_config=client_config,
        out_dir=args.output_dir,
    )

    result = report.crawl_result

    logger.info(
        (
            "Collection is finished: pages_collected=%d "
            "listings=%d duplicates_skipped=%d "
        ),
        result.pages_collected,
        len(result.listings),
        result.duplicates_skipped,
    )

    logger.info(
        "Files saved in: csv=%s json=%s manifest=%s",
        report.csv_path,
        report.json_path,
        report.manifest_path,
    )

    return 1 if report.interrupted else 0


def run_application(
    args: argparse.Namespace,
) -> int:
    try:
        crawler_config = build_crawler_config(args)
        client_config = build_client_config(args)
    except ValidationError as error:
        show_config_error(error)
        return 2

    show_collection_config(
        config=crawler_config,
        client_config=client_config,
        output_dir=args.output_dir,
    )

    if args.preview:
        logger.info("Preview completed: collection was not started")
        return 0

    return asyncio.run(
        run_collection(
            args,
            crawler_config,
            client_config,
        )
    )


def main(
    argv: Sequence[str] | None = None,
) -> int:
    configure_logging()

    show_banner()

    args = parse_args(argv)
    if args.interactive:
        args = prompt_for_args(args)
    return run_application(args)


if __name__ == "__main__":
    raise SystemExit(main())
