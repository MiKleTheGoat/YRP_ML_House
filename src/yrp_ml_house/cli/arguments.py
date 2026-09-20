import argparse
from collections.abc import Sequence
from pathlib import Path

from rich.console import Console
from rich.prompt import FloatPrompt, IntPrompt, Prompt

from yrp_ml_house.ingestion.yandex.client import ClientConfig
from yrp_ml_house.ingestion.yandex.crawler import CrawlerCfg
from yrp_ml_house.ingestion.yandex.filters import SearchFilters

console = Console()


def _prompt_optional_int(label: str, default: int | None) -> int | None:
    default_text = "" if default is None else str(default)

    while True:
        raw_value = Prompt.ask(
            label,
            default=default_text,
            show_default=default is not None,
        ).strip()

        if not raw_value:
            return None
        try:
            return int(raw_value)
        except ValueError:
            console.print("[bold red]Enter a number or leave the field empty[/]")


def _prompt_optional_float(label: str, default: float | None) -> float | None:
    default_text = "" if default is None else str(default)

    while True:
        raw_value = Prompt.ask(
            label,
            default=default_text,
            show_default=default is not None,
        ).strip()

        if not raw_value:
            return None

        normalized_value = raw_value.replace(",", ".")

        try:
            return float(normalized_value)
        except ValueError:
            console.print(
                "[bold red]Enter a number or leave the field empty[/]",
            )


def _prompt_rooms(label: str, default: Sequence[int]) -> list[int]:
    default_text = " ".join(str(room) for room in default)

    while True:
        raw_value = Prompt.ask(
            label,
            default=default_text,
            show_default=bool(default),
        ).strip()

        if not raw_value:
            return []

        normalized_value = raw_value.replace(",", " ")

        try:
            return [int(room) for room in normalized_value.split()]
        except ValueError:
            console.print(
                "[bold red]Enter room numbers separated by spaces or commas[/]"
            )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Yandex ML House ingestion tool",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--start-page",
        type=int,
        default=1,
        metavar="PAGE",
        help="Номер 1-ой страницы",
    )

    parser.add_argument(
        "--page-count",
        type=int,
        default=1,
        metavar="COUNT",
        help="Количество собираемых страниц",
    )

    parser.add_argument(
        "--delay-min",
        type=float,
        default=1.5,
        metavar="SECONDS",
        help="Минимальная задержка между страницами",
    )

    parser.add_argument(
        "--delay-max",
        type=float,
        default=3.5,
        metavar="SECONDS",
        help="Максимальная задержка между страницами",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        metavar="PATH",
        help="Директория для CSV и JSON",
    )

    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Configure interactive mode",
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Show preview without starting parser",
    )

    parser.add_argument(
        "--price-min", type=int, default=None, metavar="RUB", help="Минимальная цена"
    )

    parser.add_argument(
        "--price-max", type=int, default=None, metavar="RUB", help="Максимальная цена"
    )

    parser.add_argument(
        "--area-min",
        type=float,
        default=None,
        metavar="M2",
        help="Минимальная общая площадь",
    )

    parser.add_argument(
        "--area-max",
        type=float,
        default=None,
        metavar="M2",
        help="Максимальная общая площадь",
    )

    parser.add_argument(
        "--rooms",
        type=int,
        nargs="+",
        default=(),
        metavar="COUNT",
        help="Количество комнат: --rooms 1 2 3",
    )

    return parser


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def prompt_for_args(args: argparse.Namespace) -> argparse.Namespace:
    args.start_page = IntPrompt.ask(
        "[bold cyan]◆[/] [bold white]First page[/]",
        default=args.start_page,
    )

    args.page_count = IntPrompt.ask(
        "[bold cyan]◆[/] [bold white]Number of pages[/]",
        default=args.page_count,
    )

    args.delay_min = FloatPrompt.ask(
        "[bold cyan]◆[/] [bold white]Minimum delay in seconds[/]",
        default=args.delay_min,
    )

    args.delay_max = FloatPrompt.ask(
        "[bold cyan]◆[/] [bold white]Maximum delay in seconds[/]",
        default=args.delay_max,
    )

    args.output_dir = Path(
        Prompt.ask(
            "[bold cyan]◆[/] [bold white]Output directory[/]",
            default=str(args.output_dir),
        )
    )

    args.price_min = _prompt_optional_int(
        "[bold cyan]◆[/] [bold white]Minimum price[/]",
        args.price_min,
    )

    args.price_max = _prompt_optional_int(
        "[bold cyan]◆[/] [bold white]Maximum price[/]",
        args.price_max,
    )

    args.area_min = _prompt_optional_float(
        "[bold cyan]◆[/] [bold white]Minimum area[/]",
        args.area_min,
    )

    args.area_max = _prompt_optional_float(
        "[bold cyan]◆[/] [bold white]Maximum area[/]",
        args.area_max,
    )

    args.rooms = _prompt_rooms(
        "[bold cyan]◆[/] [bold white]Rooms[/]",
        args.rooms,
    )

    return args


def build_crawler_config(args: argparse.Namespace) -> CrawlerCfg:
    return CrawlerCfg(
        start_page=args.start_page,
        page_count=args.page_count,
        delay_min_seconds=args.delay_min,
        delay_max_seconds=args.delay_max,
    )


def build_client_config(
    args: argparse.Namespace,
) -> ClientConfig:
    filters = SearchFilters(
        price_min=args.price_min,
        price_max=args.price_max,
        area_min=args.area_min,
        area_max=args.area_max,
        rooms_total=tuple(args.rooms),
    )

    return ClientConfig(filters=filters)
