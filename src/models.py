import os

from faster_whisper import download_model
from faster_whisper.utils import _MODELS
from huggingface_hub import hf_hub_download, logging
from tqdm import tqdm

from src.ui import build_download_progress

# Warnings like "set a HF_TOKEN" would break up the progress bar.
logging.set_verbosity_error()

# Nearly all of a model's size is in this file.
WEIGHTS_FILE = "model.bin"


def is_downloaded(model):
    try:
        path = download_model(model, local_files_only=True)
    except Exception:
        return False
    # An interrupted download can leave the folder without the weights.
    return os.path.isfile(os.path.join(path, WEIGHTS_FILE))


def download_weights(model):
    # faster-whisper downloads silently, so fetch the big file ourselves to show
    # progress. WhisperModel then finds it and only adds the small files.
    repo_id = model if "/" in model else _MODELS.get(model)
    if repo_id is None or os.path.isdir(model) or is_downloaded(model):
        return

    with build_download_progress() as progress:
        task = progress.add_task(f"Downloading {model}", total=None)

        class ProgressBridge(tqdm):
            # Hugging Face reports progress to a tqdm bar. This one stays hidden
            # and passes the numbers on to our own bar.
            def __init__(self, *args, total=None, initial=0, **kwargs):
                super().__init__(total=total, initial=initial, disable=True)
                self.written = self.received = initial
                progress.update(task, total=total, completed=initial)

            def update(self, n=1):
                self.written += n
                self.show()

            def update_transfer(self, n=1):
                self.received += n
                self.show()

            def set_transfer_postfix_str(self, *args, **kwargs):
                pass

            def show(self):
                # Data is received first and written to disk in larger steps.
                progress.update(task, completed=max(self.written, self.received))

        hf_hub_download(repo_id, WEIGHTS_FILE, tqdm_class=ProgressBridge)
        total = progress.tasks[0].total or 1
        progress.update(task, total=total, completed=total)
