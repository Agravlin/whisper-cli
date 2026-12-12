import os
import shutil

import questionary

from src.transcribe import get_duration_seconds, resolve_output_path

MEDIA_EXTENSIONS = {
    ".aac", ".flac", ".m4a", ".mkv", ".mov", ".mp3", ".mp4",
    ".ogg", ".opus", ".wav", ".webm",
}
SEARCH_DIRS = ["audio_files", "."]
MODELS = [
    ("tiny", "fastest, least accurate"),
    ("small", "fast"),
    ("medium", "default"),
    ("large-v3-turbo", "accurate, faster than large-v3"),
    ("large-v3", "most accurate, slowest"),
]


def find_media_files():
    paths = []
    for directory in SEARCH_DIRS:
        if not os.path.isdir(directory):
            continue
        for name in os.listdir(directory):
            path = os.path.normpath(os.path.join(directory, name))
            extension = os.path.splitext(name)[1].lower()
            if extension in MEDIA_EXTENSIONS and os.path.isfile(path):
                paths.append(path)
    return sorted(paths, key=os.path.getmtime, reverse=True)


def describe_file(path):
    try:
        duration = get_duration_seconds(path)
    except Exception:
        duration = None

    details = [] if duration is None else [f"{duration / 60:.0f} min"]
    if os.path.exists(resolve_output_path(path, None)):
        details.append("already transcribed")
    return f"{path}  ({', '.join(details)})" if details else path


def parse_time(text):
    # Accepts seconds, mm:ss or hh:mm:ss
    seconds = 0.0
    for part in text.strip().split(":"):
        value = float(part)
        if not 0 <= value < float("inf"):
            raise ValueError("time must be a positive number")
        seconds = seconds * 60 + value
    return seconds


def validate_time(text):
    if not text.strip():
        return True
    try:
        parse_time(text)
    except ValueError:
        return "Use seconds, mm:ss or hh:mm:ss"
    return True


def ask_file():
    choices = [
        questionary.Choice(describe_file(path), value=path)
        for path in find_media_files()
    ]
    choices.append(questionary.Choice("Enter another path...", value=""))

    path = questionary.select(
        "Which file do you want to transcribe?",
        choices=choices,
        use_search_filter=True,
        use_jk_keys=False,
        instruction="(arrow keys to move, type to filter)",
    ).unsafe_ask()
    if path:
        return path

    path = questionary.path(
        "File path:",
        validate=lambda text: os.path.isfile(os.path.expanduser(text))
        or "File not found",
    ).unsafe_ask()
    return os.path.expanduser(path)


def ask_settings():
    args = []

    model = questionary.select(
        "Model:",
        choices=[
            questionary.Choice(f"{name}  ({note})", value=name)
            for name, note in MODELS
        ],
        default="medium",
    ).unsafe_ask()
    args += ["--model", model]

    language = questionary.text(
        "Language code, e.g. en or tr (empty = detect automatically):"
    ).unsafe_ask()
    if language.strip():
        args += ["--language", language.strip().lower()]

    if shutil.which("ffmpeg") is None:
        print("  Install ffmpeg to transcribe only part of a file.")
        return args

    for flag, question in (
        ("--start", "Start at (empty = beginning):"),
        ("--end", "Stop at (empty = end of file):"),
    ):
        time_text = questionary.text(question, validate=validate_time).unsafe_ask()
        if time_text.strip():
            args += [flag, str(parse_time(time_text))]

    return args


def ask_args():
    # Returns the answers as command line arguments, so that the menu and the
    # flags share the same defaults and validation
    path = ask_file()
    args = [path]

    change_settings = questionary.select(
        "Settings:",
        choices=[
            questionary.Choice(
                "Use defaults  (medium model, detect language, whole file)",
                value=False,
            ),
            questionary.Choice("Change settings...", value=True),
        ],
    ).unsafe_ask()
    if change_settings:
        args += ask_settings()

    output_file = resolve_output_path(path, None)
    if os.path.exists(output_file):
        overwrite = questionary.confirm(
            f"{output_file} already exists. Overwrite it?", default=False
        ).unsafe_ask()
        if not overwrite:
            output_file = questionary.text(
                "Save the transcript as:",
                validate=lambda text: bool(text.strip()) or "Enter a file name",
            ).unsafe_ask()
            args += ["--output", output_file.strip()]

    return args
