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

pip puts the libraries inside your virtual environment, and your system
doesn't look there by default. So each time you open a new terminal and
activate the environment, also run the line for your system to point it
to them.

On Linux or WSL:

```bash
export LD_LIBRARY_PATH="$(dirname "$(find "$VIRTUAL_ENV" -name 'libcublas.so.12' | head -1)")":"$(dirname "$(find "$VIRTUAL_ENV" -name 'libcudnn.so.9' | head -1)")":$LD_LIBRARY_PATH
```

On Windows (PowerShell):

```powershell
$env:PATH = (python -c "import os, nvidia.cublas, nvidia.cudnn; print(os.path.join(nvidia.cublas.__path__[0], 'bin') + ';' + os.path.join(nvidia.cudnn.__path__[0], 'bin'))") + ";" + $env:PATH
```

> Tip for Linux/WSL: You can add the export line at the end of `.venv/bin/activate` 
so that it runs automatically when you activate the virtual environment.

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

Your system finds libraries installed this way on its own, so you don't
need the `export` or `$env:PATH` line.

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

```bash
python main.py <audiofile>
```

---

# Examples

```bash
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
| `--verbose` | Show FFmpeg logs during trimming | off |
