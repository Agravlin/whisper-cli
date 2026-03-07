import subprocess
import tempfile
import os


def trim_audio(input_path, start=None, end=None, verbose=False):
    if start is None and end is None:
        return input_path, False

    s = 0 if start is None else start
    e = "EOF" if end is None else end
    print(f"[trim] Cropping audio: {s}s -> {e}s")

    if start is not None and end is not None and end <= start:
        raise ValueError("end must be greater than start")

    ext = os.path.splitext(input_path)[1] or ".tmp"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    output_path = temp_file.name
    temp_file.close()

    cmd = ["ffmpeg", "-y"]

    if start is not None:
        cmd += ["-ss", str(start)]

    cmd += ["-i", input_path]

    if end is not None:
        if start is not None:
            duration = end - start
            cmd += ["-t", str(duration)]
        else:
            cmd += ["-to", str(end)]

    cmd += ["-c", "copy", output_path]

    try:
        subprocess.run(
            cmd,
            stdout=None if verbose else subprocess.DEVNULL,
            stderr=None if verbose else subprocess.DEVNULL,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("ffmpeg failed while trimming audio") from exc
    except FileNotFoundError as exc:
        raise RuntimeError("ffmpeg is not installed or not in PATH") from exc

    print(f"[trim] Output file: {output_path}")
    return output_path, True


def cleanup_temp(path, was_trimmed):
    if was_trimmed and os.path.exists(path):
        os.remove(path)