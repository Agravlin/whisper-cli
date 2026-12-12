import argparse
import os
import shlex
import sys
import time

import av
from faster_whisper import WhisperModel, decode_audio

from src.cuda_libs import load_cuda_libs
from src.models import download_weights
from src.trim_audio import cleanup_temp, trim_audio
from src.ui import (
    build_progress,
    console,
    format_duration,
    print_error,
    print_field,
    print_success,
)

# whisper model was trained on 16kHz audio
# see https://github.com/openai/whisper/blob/main/whisper/audio.py#L13
# for more information section 2.2 of the Whisper paper: https://arxiv.org/abs/2212.04356
SAMPLE_RATE = 16000


def format_ts(seconds):
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{hrs:02}:{mins:02}:{secs:02}.{ms:03}"


def get_duration_seconds(audio_path):
    container = av.open(audio_path)
    try:
        if container.duration is None:
            return None
        return float(container.duration / 1_000_000)
    finally:
        container.close()


def resolve_output_path(audio_file, output_override):
    if output_override:
        output_dir = os.path.dirname(output_override)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        return output_override

    os.makedirs("text_files", exist_ok=True)
    base_name = os.path.splitext(os.path.basename(audio_file))[0]
    return os.path.join("text_files", f"{base_name}.txt")


def transcribe_chunked(model, audio_path, language, chunk_seconds):
    # faster-whisper builds the mel spectrogram for the whole input at once,
    # which exhausts RAM on long files, so feed it fixed-size chunks instead.
    audio = decode_audio(audio_path, sampling_rate=SAMPLE_RATE)
    chunk_samples = int(chunk_seconds * SAMPLE_RATE)
    prompt = None

    for offset in range(0, len(audio), chunk_samples):
        chunk = audio[offset : offset + chunk_samples]
        segments, info = model.transcribe(
            chunk, language=language, initial_prompt=prompt
        )
        # Lock in the detected language so later chunks stay consistent.
        language = language or info.language
        offset_sec = offset / SAMPLE_RATE

        # We give the segment in pieces as a generator
        # So the caller gets a segment in each iteration
        for segment in segments:
            # Provided info: (start, end, transcription)
            yield offset_sec + segment.start, offset_sec + segment.end, segment.text
            prompt = segment.text


def build_parser():
    parser = argparse.ArgumentParser(
        description="Transcribe audio/video using faster-whisper. "
        "Run without arguments to choose a file and settings from a menu."
    )
    parser.add_argument("audiofile", help="Path to audio or video input file")
    parser.add_argument("--model", default="medium", help="Whisper model name")
    parser.add_argument("--language", default=None, help="Language code, e.g. en")
    parser.add_argument("--start", type=float, default=None, help="Trim start in seconds")
    parser.add_argument("--end", type=float, default=None, help="Trim end in seconds")
    parser.add_argument(
        "--output",
        default=None,
        help="Output transcript path (default: text_files/<input_basename>.txt)",
    )
    parser.add_argument(
        "--device",
        default="auto",
        choices=["cuda", "cpu", "auto"],
        help="Inference device",
    )
    parser.add_argument(
        "--compute-type",
        default=None,
        help="CTranslate2 compute type (default: float16 on CUDA, int8 on CPU)",
    )
    parser.add_argument(
        "--chunk-minutes",
        type=float,
        default=10,
        help="Transcribe in chunks of this length to bound memory use",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show ffmpeg output while trimming",
    )
    return parser


def resolve_runtime_options(device, compute_type):
    resolved_device = device
    if resolved_device == "auto":
        try:
            import ctranslate2

            resolved_device = (
                "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            )
        except Exception:
            resolved_device = "cpu"

    resolved_compute_type = compute_type
    if resolved_compute_type is None:
        resolved_compute_type = "float16" if resolved_device == "cuda" else "int8"

    return resolved_device, resolved_compute_type


def validate_args(args, parser):
    if not os.path.isfile(args.audiofile):
        parser.error(f"Input file does not exist: {args.audiofile}")

    if args.start is not None and args.start < 0:
        parser.error("--start must be >= 0")

    if args.end is not None and args.end < 0:
        parser.error("--end must be >= 0")

    if args.start is not None and args.end is not None and args.end <= args.start:
        parser.error("--end must be greater than --start")

    if args.chunk_minutes <= 0:
        parser.error("--chunk-minutes must be > 0")


def fail(message):
    print_error(message)
    sys.exit(1)


def main():
    parser = build_parser()
    argv = sys.argv[1:]
    from_menu = not argv and sys.stdin.isatty()

    if from_menu:
        from src.interactive import ask_args

        try:
            argv = ask_args()
        except KeyboardInterrupt:
            print_error("Cancelled.")
            sys.exit(130)

    args = parser.parse_args(argv)
    validate_args(args, parser)

    audio_file = args.audiofile
    output_file = resolve_output_path(audio_file, args.output)

    try:
        duration = get_duration_seconds(audio_file)
    except Exception as exc:
        fail(f"Error reading media file: {exc}")

    try:
        processed_audio_path, was_trimmed = trim_audio(
            audio_file,
            start=args.start,
            end=args.end,
            verbose=args.verbose,
        )
    except Exception as exc:
        fail(f"Error trimming audio: {exc}")

    part_start = args.start or 0
    effective_duration = duration
    if was_trimmed:
        effective_duration = get_duration_seconds(processed_audio_path)

    total_start = time.time()

    resolved_device, resolved_compute_type = resolve_runtime_options(
        args.device,
        args.compute_type,
    )

    console.print()
    print_field("File", audio_file)
    if duration is not None:
        print_field("Length", format_duration(duration))
    if was_trimmed:
        part_end = "end" if args.end is None else format_duration(args.end)
        print_field("Part", f"{format_duration(part_start)} to {part_end}")
    print_field("Model", f"{args.model} on {resolved_device} ({resolved_compute_type})")
    console.print()

    if resolved_device == "cuda":
        load_cuda_libs()

    try:
        download_weights(args.model)
        with console.status("Loading model...", spinner_style="cyan"):
            model = WhisperModel(
                args.model,
                device=resolved_device,
                compute_type=resolved_compute_type,
            )
        segments = transcribe_chunked(
            model,
            processed_audio_path,
            args.language,
            args.chunk_minutes * 60,
        )

        with (
            open(output_file, "w", encoding="utf-8") as transcript,
            build_progress() as progress,
        ):
            # Without a known duration the bar just shows activity.
            task = progress.add_task("Transcribing", total=effective_duration or None)

            for start, end, text in segments:
                # Times are relative to the trimmed part, so shift them back.
                file_start = format_ts(part_start + start)
                file_end = format_ts(part_start + end)
                transcript.write(f"[{file_start} -> {file_end}] {text}\n")
                progress.update(task, completed=end)

            # The last segment can end before the audio does, e.g. on silence.
            total = effective_duration or 1
            progress.update(task, total=total, completed=total)
    except KeyboardInterrupt:
        print_error("Cancelled. The transcript may be incomplete.")
        sys.exit(130)
    except Exception as exc:
        fail(f"Error during transcription: {exc}")
    finally:
        cleanup_temp(processed_audio_path, was_trimmed)

    console.print()
    print_success(f"Done in {format_duration(time.time() - total_start)}")
    print_field("Transcript", output_file)
    if from_menu:
        print_field("Run again", f"python main.py {shlex.join(argv)}")
