import argparse
import os
import shlex
import sys
import time

import av
from faster_whisper import WhisperModel, decode_audio

from src.cuda_libs import load_cuda_libs
from src.trim_audio import cleanup_temp, trim_audio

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


def main():
    parser = build_parser()
    argv = sys.argv[1:]

    if not argv and sys.stdin.isatty():
        from src.interactive import ask_args

        try:
            argv = ask_args()
        except KeyboardInterrupt:
            parser.exit(status=130, message="Cancelled.\n")
        print(f"\nSame as: python main.py {shlex.join(argv)}")

    args = parser.parse_args(argv)
    validate_args(args, parser)

    audio_file = args.audiofile
    output_file = resolve_output_path(audio_file, args.output)

    try:
        duration = get_duration_seconds(audio_file)
    except Exception as exc:
        parser.exit(status=1, message=f"Error reading media file: {exc}\n")

    if duration is not None:
        print(f"\nAudio length: {duration:.2f} sec")

    try:
        processed_audio_path, was_trimmed = trim_audio(
            audio_file,
            start=args.start,
            end=args.end,
            verbose=args.verbose,
        )
    except Exception as exc:
        parser.exit(status=1, message=f"Error trimming audio: {exc}\n")

    effective_duration = duration
    if was_trimmed:
        cropped_duration = get_duration_seconds(processed_audio_path)
        if cropped_duration is not None:
            print(f"Cropped length: {cropped_duration:.2f} sec")
        effective_duration = cropped_duration

    total_start = time.time()

    resolved_device, resolved_compute_type = resolve_runtime_options(
        args.device,
        args.compute_type,
    )

    if resolved_device == "cuda":
        load_cuda_libs()

    try:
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
    except Exception as exc:
        cleanup_temp(processed_audio_path, was_trimmed)
        parser.exit(status=1, message=f"Error during transcription: {exc}\n")

    try:
        with open(output_file, "w", encoding="utf-8") as transcript:
            for start, end, text in segments:
                transcript.write(f"[{format_ts(start)} -> {format_ts(end)}] {text}\n")

                if effective_duration and effective_duration > 0:
                    percent = min((end / effective_duration) * 100, 100)
                    print(f"\rProgress: {percent:5.1f}%", end="", flush=True)
    except Exception as exc:
        cleanup_temp(processed_audio_path, was_trimmed)
        parser.exit(status=1, message=f"Error writing output file: {exc}\n")

    total_end = time.time()

    print("\nDone.")
    print(f"Output: {output_file}")
    print("Total time:", round(total_end - total_start, 2), "sec")

    cleanup_temp(processed_audio_path, was_trimmed)