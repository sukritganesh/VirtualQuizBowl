"""Provision the desktop AI pack and serve only this running game's session."""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener, urlopen

DATA = Path(os.environ["VQB_AI_DATA"])
MODELS = Path(os.environ["VQB_MODELS_DIR"])
OLLAMA_VERSION = "0.40.19"
OLLAMA_SHA = "0114b9f103d783b96f14390cf7f11d0fa360040b3ee9941f370fdee503cca308"
LOCAL = build_opener(ProxyHandler({}))


def step(message):
    print("STEP " + message, flush=True)


def listening(address):
    try:
        with LOCAL.open(address + "/api/version", timeout=2) as response:
            return bool(json.load(response).get("version"))
    except (OSError, ValueError, URLError):
        return False


def private_ollama():
    installed = shutil.which("ollama.exe")
    if not installed:
        candidate = Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama/ollama.exe"
        if candidate.is_file():
            installed = str(candidate)
    if installed:
        return installed
    target = DATA / "runtime" / ("ollama-" + OLLAMA_VERSION)
    if not (target / "ollama.exe").is_file():
        step("Downloading the local Ollama runtime")
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            archive = Path(temp) / "ollama.zip"
            url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-windows-amd64.zip"
            with urlopen(url, timeout=120) as response, archive.open("wb") as dest:
                digest = hashlib.sha256()
                count = 0
                last = 0
                while chunk := response.read(1024 * 1024):
                    dest.write(chunk)
                    digest.update(chunk)
                    count += len(chunk)
                    if count - last > 32 * 1024 * 1024:
                        step(f"Downloading Ollama · {count // 1_000_000} of 1,719 MB")
                        last = count
            if digest.hexdigest() != OLLAMA_SHA:
                raise ValueError("Ollama download verification failed. Please retry.")
            step("Unpacking Ollama")
            staged = Path(temp) / "unpacked"
            with zipfile.ZipFile(archive) as package:
                package.extractall(staged)
            if not (staged / "ollama.exe").is_file():
                raise ValueError("Ollama executable missing from the verified archive.")
            staged.rename(target)
    return str(target / "ollama.exe")


def start_judge():
    address = "http://127.0.0.1:11434"
    if listening(address):
        return address, None
    exe = private_ollama()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    host = f"127.0.0.1:{port}"
    address = "http://" + host
    child = subprocess.Popen([exe, "serve"], env={**os.environ, "OLLAMA_HOST": host},
                             stdout=sys.stderr, stderr=sys.stderr, creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(90):
        if listening(address):
            return address, child
        if child.poll() is not None:
            break
        time.sleep(.5)
    child.terminate()
    raise RuntimeError("Ollama could not start. See ai-setup.log and retry.")


def ensure_judge(address, model):
    with LOCAL.open(address + "/api/tags", timeout=10) as response:
        if any(item["name"] == model for item in json.load(response)["models"]):
            return
    step("Downloading the answer judge")
    request = Request(address + "/api/pull", data=json.dumps({"model": model, "stream": True}).encode(),
                      headers={"Content-Type": "application/json"})
    with LOCAL.open(request, timeout=180) as response:
        previous = ""
        for line in response:
            progress = json.loads(line)
            if "error" in progress:
                raise RuntimeError(progress["error"])
            total = progress.get("total", 0)
            message = (f"Downloading judge layer · {progress.get('completed', 0) * 100 // total}%"
                       if total else "Answer judge · " + progress["status"])
            if message != previous:
                step(message)
                previous = message
        if previous != "Answer judge · success":
            raise RuntimeError("Judge download was interrupted. Retry to continue.")


def main():
    import uvicorn
    from . import prepare
    from .prepare_narration import kokoro
    step("Preparing Kokoro host voices")
    kokoro(MODELS / "narration" / "kokoro")
    step("Preparing Whisper speech recognition")
    whisper_dir = MODELS / "large-v3-turbo"
    prepare.whisper(whisper_dir)
    os.environ["VQB_WHISPER_MODEL"] = str(whisper_dir)
    step("Connecting to the local answer judge")
    address, child = start_judge()
    try:
        os.environ["VQB_OLLAMA_URL"] = address
        from . import inference
        ensure_judge(address, inference.OLLAMA_MODEL)
        step("Checking speech recognition and the answer judge")
        inference.ready()
        # Bind before publishing the port so two installations can coexist.
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            server = uvicorn.Server(uvicorn.Config("api.server:app", access_log=False))
            print(f"READY {listener.getsockname()[1]}", flush=True)
            server.run(sockets=[listener])
    finally:
        if child is not None:
            child.terminate()
            child.wait(timeout=10)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        traceback.print_exc(file=sys.stderr)
        print("ERROR " + (str(error).splitlines() or ["Local AI setup failed"])[0][:240], flush=True)
        sys.exit(1)
