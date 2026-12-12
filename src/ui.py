import questionary
from rich.console import Console
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.text import Text
from rich.theme import Theme

THEME = Theme(
    {
        "progress.percentage": "bold",
        "progress.elapsed": "dim",
        "progress.remaining": "default",
        "progress.download": "default",
        "progress.data.speed": "dim",
    }
)
console = Console(theme=THEME, highlight=False)
error_console = Console(stderr=True, highlight=False)

# Named colors follow the user's terminal theme, so they stay readable
# on both dark and light backgrounds.
MENU_STYLE = questionary.Style(
    [
        ("qmark", "fg:ansicyan bold"),
        ("question", "bold"),
        ("answer", "fg:ansicyan"),
        ("pointer", "fg:ansicyan bold"),
        ("highlighted", "fg:ansicyan bold"),
        ("selected", "noreverse"),  # the default choice, gray box otherwise
        ("instruction", "fg:ansibrightblack"),
        ("validation-toolbar", "fg:ansired bg:default noreverse"),
    ]
)


def format_duration(seconds):
    minutes, secs = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def print_banner():
    console.print("\n[bold cyan]whisper-cli[/]  [dim]audio and video to text[/]\n")


def print_field(label, value):
    # soft_wrap keeps long paths and commands in one piece for copy-paste.
    line = Text.assemble((f"  {label:<12}", "dim"), str(value))
    console.print(line, soft_wrap=True)


def print_success(message):
    console.print(Text.assemble(("✓ ", "bold green"), (message, "bold")))


def print_error(message):
    line = Text.assemble(("✗ ", "bold red"), str(message))
    error_console.print(line, soft_wrap=True)


def build_progress():
    return Progress(
        SpinnerColumn(style="cyan"),
        TextColumn("{task.description}"),
        BarColumn(complete_style="cyan", finished_style="green", pulse_style="cyan"),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        TextColumn("[dim]left[/]"),
        TimeRemainingColumn(),
        console=console,
    )


def build_download_progress():
    return Progress(
        SpinnerColumn(style="cyan"),
        TextColumn("{task.description}"),
        BarColumn(complete_style="cyan", finished_style="green", pulse_style="cyan"),
        DownloadColumn(),
        TransferSpeedColumn(),
        TextColumn("[dim]left[/]"),
        TimeRemainingColumn(),
        console=console,
    )
