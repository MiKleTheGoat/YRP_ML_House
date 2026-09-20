from pathlib import Path

from pydantic import ValidationError
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from yrp_ml_house.ingestion.yandex.client import ClientConfig
from yrp_ml_house.ingestion.yandex.crawler import CrawlerCfg

console = Console()

Y_LETTER = """\
  ██╗   ██╗
  ╚██╗ ██╔╝
   ╚████╔╝
    ╚██╔╝
     ██║
     ╚═╝"""


R_LETTER = """\
  ██████╗
  ██╔══██╗
  ██████╔╝
  ██╔══██╗
  ██║  ██║
  ╚═╝  ╚═╝"""


P_LETTER = """\
  ██████╗
  ██╔══██╗
  ██████╔╝
  ██╔═══╝
  ██║
  ╚═╝"""


def show_banner() -> None:
    logo = Table.grid(
        padding=(0, 2),
    )
    logo.add_row(
        Text(Y_LETTER, style="bold cyan"),
        Text(R_LETTER, style="bold bright_blue"),
        Text(P_LETTER, style="bold cyan"),
    )

    panel = Panel(
        logo,
        title="[bold white]YRP ML House[/]",
        subtitle="[dim]Realty ingestion • ML • Map[/]",
        border_style="bright_blue",
        expand=False,
        padding=(1, 3),
    )

    console.print(
        panel,
        justify="center",
    )


def _format_number(value: int | float) -> str:
    if isinstance(value, int):
        formatted = f"{value:,}"
    else:
        formatted = f"{value:,.2f}".rstrip("0").rstrip(".")

    return formatted.replace(",", " ")


def _format_range(
    minimum: int | float | None, maximum: int | float | None, unit: str | None
) -> str:

    if minimum is None and maximum is None:
        return "Any"

    if minimum is None:
        return f"Up to {_format_number(maximum)} {unit}"

    if maximum is None:
        return f"From {_format_number(minimum)} {unit}"

    return f"{_format_number(minimum)} — {_format_number(maximum)} {unit}"


def show_collection_config(
    config: CrawlerCfg,
    client_config: ClientConfig,
    output_dir: Path,
) -> None:

    filters = client_config.filters
    last_page = config.start_page + config.page_count - 1

    table = Table.grid(
        padding=(0, 2),
    )
    table.add_column(style="bold cyan")
    table.add_column(style="white")

    table.add_row(
        "First page",
        str(config.start_page),
    )

    table.add_row(
        "Last page",
        str(last_page),
    )

    table.add_row(
        "Page count",
        str(config.page_count),
    )

    table.add_row(
        "Delay",
        (f"{config.delay_min_seconds:.1f}–{config.delay_max_seconds:.1f} seconds."),
    )

    table.add_row(
        "Price",
        _format_range(filters.price_min, filters.price_max, "RUB"),
    )

    table.add_row(
        "Area",
        _format_range(filters.area_min, filters.area_max, "m²"),
    )

    rooms = (
        ", ".join(str(room) for room in filters.rooms_total)
        if filters.rooms_total
        else "Any"
    )

    table.add_row(
        "Room",
        rooms,
    )

    table.add_row(
        "Directory",
        str(output_dir),
    )

    panel = Panel(
        table,
        title="[bold white]Parameters of Collection[/]",
        border_style="cyan",
        expand=False,
        padding=(1, 3),
    )

    console.print(
        panel,
        justify="center",
    )


def show_config_error(
    error: ValidationError,
) -> None:
    messages: list[str] = []

    for issue in error.errors():
        field = ".".join(str(part) for part in issue["loc"])
        message = issue["msg"]

        messages.append(f"[bold]{field}[/]: {message}")

    panel = Panel(
        "\n".join(messages),
        title="[bold red]Error, unrecognizable parameters[/]",
        border_style="red",
        expand=False,
        padding=(1, 2),
    )

    console.print(
        panel,
        justify="center",
    )
