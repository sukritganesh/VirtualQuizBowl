"""Download the default host and Whisper weights once, ahead of offline play."""

import hashlib
from pathlib import Path
from huggingface_hub import snapshot_download
from .prepare_narration import MODELS, kokoro

REVISION = "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf"
FILES = {"config.json": 2263, "model.bin": 1617884929, "preprocessor_config.json": 340,
         "tokenizer.json": 2710337, "vocabulary.json": 1068114}


def whisper(directory):
    marker = directory / ".desktop-revision"
    if all((directory / name).is_file() and (directory / name).stat().st_size == size for name, size in FILES.items()):
        if marker.is_file() and marker.read_text() == REVISION:
            return
        with (directory / "model.bin").open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() == "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da":
                marker.write_text(REVISION)
                return
    snapshot_download(
        "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
        revision=REVISION,
        local_dir=directory,
        allow_patterns=list(FILES),
    )
    marker.write_text(REVISION)


if __name__ == "__main__":
    kokoro(MODELS / "kokoro")
    directory = MODELS.parent / "large-v3-turbo"
    whisper(directory)
    print(f"Kokoro and Whisper ready in {directory.parent}")
