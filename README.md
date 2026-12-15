# Whisper-cli

A lightweight CLI for audio/video transcription using [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

![Menu listing three audio files with their length, one marked as done](docs/menu.png)

![Terminal output of a finished transcription: file, model, progress bar and transcript path](docs/output.png)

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

**On Linux, WSL or Windows**, to run on your GPU you need:

- an NVIDIA GPU
- the NVIDIA drivers installed
- the CUDA 12 **cuBLAS** and **cuDNN 9** libraries

These libraries are not in `requirements.txt`, so you don't need to
install them if you only want to run on CPU.
However, if you want to run on your GPU, install them in one of the two
ways below.

**Option A: install them with pip (recommended)**

With your virtual environment activated, run:

```bash
pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```

That's it: the CLI finds these libraries on its own when it runs on your GPU.

**Option B: install them system-wide**

On Linux or WSL, first add NVIDIA's CUDA apt repository by following the
official guide below. If you're on WSL, pick the `wsl-ubuntu` repository
and don't install a Linux GPU driver: WSL already uses your Windows driver.

Then run:

```bash
sudo apt install libcublas-12-8 libcudnn9-cuda-12
```

On Windows, install the CUDA Toolkit 12 and cuDNN 9 with NVIDIA's
installers from the guides below, and make sure their `bin` folders are in
your `PATH`.

Official NVIDIA guides:

- **CUDA (Linux):** https://docs.nvidia.com/cuda/cuda-installation-guide-linux/
- **cuDNN (Linux):** https://docs.nvidia.com/deeplearning/cudnn/installation/latest/linux.html
- **CUDA (Windows):** https://docs.nvidia.com/cuda/cuda-installation-guide-microsoft-windows/
- **cuDNN (Windows):** https://docs.nvidia.com/deeplearning/cudnn/installation/latest/windows.html

If CUDA is not available, run the CLI on CPU instead:

```bash
python main.py audio.mp4 --device cpu
```

### 4. Run the CLI

Run it without arguments to pick a file and settings from a menu:

```bash
python main.py
```

The menu lists the audio files in `audio_files/` and in your current folder.
Use the arrow keys to move, or type to filter the list.

If you already know what you want, pass the file and options directly:

```bash
python main.py <audiofile>
```

When you transcribe a file from the CLI, you get the corresponding command line printed at the end, so you can run it directly next time without going through the menu if you prefer.

---

# Examples

```bash
python main.py                                  # choose from a menu
python main.py audio.mp4                        # basic transcription
python main.py audio.mp4 --model small          # smaller model
python main.py audio.mp4 --language en          # English transcription
python main.py audio.mp4 --start 10 --end 45    # transcribe between 10 and 45 seconds
python main.py audio.mp4 --device cpu           # run on CPU
python main.py audio.mp4 --output custom.txt    # custom output file
python main.py audio.mp4 --verbose              # show FFmpeg logs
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
python main.py audio_files/audio.mp4 --output text_files/myfile.txt
```

---

# Docker

You can also run the tool using Docker without installing Python or ffmpeg locally.

For repeated runs, I recommend using the same container so that the downloaded
models remain cached and do not need to be downloaded again from Hugging Face.

## GPU version

GPU support requires NVIDIA Container Toolkit:
https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html

### Download the image

```bash
docker pull agravlin/faster-whisper-cli:gpu
```

### Run

```bash
docker run -id --name whisper-cli-gpu --gpus all \
  -v $(pwd):/work \
  -w /work \
  agravlin/faster-whisper-cli:gpu
```

> **Note:** `-v "$(pwd):/work"` mounts your current directory into the container. On Windows (PowerShell), use ${PWD} instead. You can also copy files manually with `docker cp` if you don't prefer this.

Run the command inside the container:

```bash
docker exec -it whisper-cli-gpu python3 /app/main.py audio_files/audio.mp4
```

You can also start an interactive shell and run commands manually:

```bash
docker run -it --gpus all \
  -v $(pwd):/work \
  -w /work \
  agravlin/faster-whisper-cli:gpu \
  bash
```

Reuse the same container in future sessions:

```bash
docker start whisper-cli-gpu
docker exec -it whisper-cli-gpu python3 /app/main.py audio_files/audio.mp4
```

---

## CPU version

### Download the image

```bash
docker pull agravlin/faster-whisper-cli:cpu
```

### Run

```bash
docker run -id --name whisper-cli-cpu \
  -v $(pwd):/work \
  -w /work \
  agravlin/faster-whisper-cli:cpu
```

> **Note:** `-v "$(pwd):/work"` mounts your current directory into the container. On Windows (PowerShell), use ${PWD} instead. You can also copy files manually with `docker cp` if you don't prefer this.

Run the command inside the container:

```bash
docker exec -it whisper-cli-cpu python3 /app/main.py audio_files/audio.mp4 --device cpu
``` 

You can also start an interactive shell and run commands manually:

```bash
docker run -it \
  -v $(pwd):/work \
  -w /work \
  agravlin/faster-whisper-cli:cpu \
  bash
```

Reuse the same container in future sessions:

```bash
docker start whisper-cli-cpu
docker exec -it whisper-cli-cpu python3 /app/main.py audio_files/audio.mp4 --device cpu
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
| `--compute-type` | CTranslate2 compute type (e.g. `float16`, `int8`) affecting speed and memory usage | auto (`float16` on CUDA, `int8` on CPU) |
| `--chunk-minutes` | Transcribe in chunks of this many minutes; lower it if you run out of memory | `10` |
| `--verbose` | Show FFmpeg logs during trimming | off |
