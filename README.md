# Whisper-cli

A lightweight CLI for audio/video transcription using [faster-whisper](https://github.com/SYSTRAN/faster-whisper).


## Getting Started

### 1. Install dependencies

Create a virtual environment (recommended):

```bash
python -m venv .venv
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Install ffmpeg

Ensure `ffmpeg` is installed and available in your `PATH`.

### 3. (Optional) Install CUDA for GPU acceleration

By default the CLI uses `auto` as the inference device.

If a CUDA-capable device is detected by the runtime, the CLI automatically
runs on GPU. Otherwise it falls back to CPU.

Running on GPU is significantly faster than CPU and is recommended for
large models or long audio files.

GPU inference requires:

- an NVIDIA GPU
- NVIDIA drivers installed
- a CUDA-compatible environment

For CUDA installation instructions see the official NVIDIA guides:

- **Linux:** https://docs.nvidia.com/cuda/cuda-installation-guide-linux/
- **Windows:** https://docs.nvidia.com/cuda/cuda-installation-guide-microsoft-windows/

If CUDA is not available, run the CLI on CPU instead:

```bash
python transcribe.py audio.mp4 --device cpu
```

### 4. Run the CLI

```bash
python transcribe.py <audiofile>
```

---

# Examples

```bash
python transcribe.py audio.mp4                        # basic transcription
python transcribe.py audio.mp4 --model small          # smaller model
python transcribe.py audio.mp4 --language en          # English transcription
python transcribe.py audio.mp4 --start 10 --end 45    # transcribe between 10 and 45 seconds
python transcribe.py audio.mp4 --device cpu           # run on CPU
python transcribe.py audio.mp4 --output custom.txt    # custom output file
python transcribe.py audio.mp4 --verbose              # show FFmpeg logs
```

---

# Output

By default transcripts are written to:

```
text_files/<input_filename>.txt
```

You can override this with:

```
--output <path>
```

Example:

```bash
python transcribe.py audio_files/audio.mp4 --output text_files/myfile.txt
```

---

# Docker

You can also run the tool using Docker without installing Python or ffmpeg locally.

The container mounts the current project directory so input and output files remain on the host.


## GPU version

GPU support requires NVIDIA Container Toolkit:
https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html

### Download the image

```bash
docker pull agravlin/faster-whisper-cli:gpu
```

### Run

```bash
docker run --rm --gpus all \
  -v $(pwd):/work \
  -w /work \
  agravlin/faster-whisper-cli:gpu \
  audio_files/audio.mp4
```

---

## CPU version

### Download the image

```bash
docker pull agravlin/faster-whisper-cli:cpu
```

### Run

```bash
docker run --rm \
  -v $(pwd):/work \
  -w /work \
  agravlin/faster-whisper-cli:cpu \
  audio_files/audio.mp4 --device cpu
```

---

# CLI options

| Option | Description | Default |
|------|-------------|--------|
| `audiofile` | Input audio or video file | – |
| `--model` | Whisper model to use, see [faster-whisper](https://github.com/SYSTRAN/faster-whisper/blob/master/README.md#benchmark) for more information | `medium` |
| `--language` | Language code | auto |
| `--start` | Trim start time in seconds | – |
| `--end` | Trim end time in seconds | – |
| `--output` | Output transcript file path | `text_files/<input>.txt` |
| `--device` | Inference device (`cuda`, `cpu`, `auto`) | `auto` |
| `--compute-type` | CTranslate2 compute type (e.g. `float16`, `int8`) affecting speed and memory usage | `float16` |
| `--verbose` | Show FFmpeg logs during trimming | off |