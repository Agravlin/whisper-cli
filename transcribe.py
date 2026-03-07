from faster_whisper import WhisperModel
import argparse
import time
import av
from trim_audio import trim_audio, cleanup_temp

def format_ts(seconds):
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{hrs:02}:{mins:02}:{secs:02}.{ms:03}"

parser = argparse.ArgumentParser()
parser.add_argument("audiofile")
parser.add_argument("--model", default="medium")
parser.add_argument("--language", default=None)
parser.add_argument("--start", type=float, default=None)
parser.add_argument("--end", type=float, default=None)

args = parser.parse_args()

audio_file = args.audiofile
model_name = args.model
language = args.language
start_time = args.start
end_time = args.end

container = av.open(audio_file)
duration = float(container.duration / 1_000_000)
container.close()

print(f"\nAudio length: {duration:.2f} sec")

processed_audio_path, was_trimmed = trim_audio(
    audio_file,
    start=start_time,
    end=end_time
)

if was_trimmed:
    cropped_container = av.open(processed_audio_path)
    cropped_duration = float(cropped_container.duration / 1_000_000)
    cropped_container.close()
    print(f"Cropped length: {cropped_duration:.2f} sec")
    effective_duration = cropped_duration
else:
    effective_duration = duration

total_start = time.time()

model = WhisperModel(model_name, device="cuda", compute_type="float16")

segments, info = model.transcribe(processed_audio_path, language=language)

output_file = audio_file + ".txt"

with open(output_file, "w", encoding="utf-8") as f:
    for segment in segments:
        f.write(f"[{format_ts(segment.start)} -> {format_ts(segment.end)}] {segment.text}\n")

        percent = (segment.end / effective_duration) * 100
        print(f"\rProgress: {percent:5.1f}%", end="", flush=True)

total_end = time.time()

print("\nDone.")
print("Total time:", round(total_end - total_start, 2), "sec")

cleanup_temp(processed_audio_path, was_trimmed)