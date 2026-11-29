import asyncio
import json
import logging
import os
import secrets
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.cors import CORSMiddleware

from . import inference, narration

app = FastAPI(title="Virtual Quiz Bowl local AI", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])
MAX_UPLOAD = 2 * 1024 * 1024
narration_slot = asyncio.Lock()


@app.post("/api/narration")
async def narrate(choice: narration.SpeechRequest, request: Request):
    # Superseded previews can leave the queue without starting an expensive render.
    async with narration_slot:
        if await request.is_disconnected():
            return Response(status_code=204)
        try:
            clip = await asyncio.to_thread(narration.render, choice.engine, choice.voice, choice.speaker, choice.text)
        except (FileNotFoundError, ImportError) as exc:
            raise HTTPException(503, f"Set up the {narration.CATALOG[choice.engine]['name']} narrator on this computer.") from exc
        except Exception as exc:
            logging.getLogger("uvicorn.error").exception("Narration failed")
            raise HTTPException(503, "This voice could not read the text.") from exc
    headers = {"Cache-Control": "no-store"}
    if clip.word_starts_ms:
        headers["X-Narration-Word-Starts-Ms"] = json.dumps(clip.word_starts_ms, separators=(",", ":"))
    return Response(clip.wav, media_type="audio/wav", headers=headers)


@app.middleware("http")
async def local_client(request: Request, call_next):
    origin = request.headers.get("origin")
    token = os.environ.get("VQB_SESSION_TOKEN")
    if origin and (origin != "https://tauri.localhost" or not token):
        return JSONResponse({"detail": "Open the Windows app."}, status_code=403)
    if token and not secrets.compare_digest(request.headers.get("x-vqb-session", "").encode(), token.encode()):
        return JSONResponse({"detail": "This session is no longer active."}, status_code=403)
    size = request.headers.get("content-length", "")
    if size.isdecimal() and int(size) > MAX_UPLOAD + 256 * 1024:
        return JSONResponse({"detail": "Recording exceeds the upload limit."}, status_code=413)
    return await call_next(request)


app.add_middleware(CORSMiddleware, allow_origins=["https://tauri.localhost"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-VQB-Session"],
                   expose_headers=["X-Narration-Word-Starts-Ms"])


@app.exception_handler(inference.NotReady)
async def dependency_error(request: Request, exc: inference.NotReady):
    logging.getLogger("uvicorn.error").warning("Local inference unavailable: %s (%s)", exc, type(exc.__cause__).__name__)
    return JSONResponse({"detail": str(exc)}, status_code=503)


@app.get("/api/ready")
def ready():
    inference.ready()
    return {"whisper": inference.WHISPER_MODEL, "device": "cuda", "judge": inference.OLLAMA_MODEL}


@app.post("/api/answers", response_model=inference.Verdict)
def grade(clip: Annotated[UploadFile, File()], key: Annotated[str, Form()]):
    try:
        question = inference.Key.model_validate_json(key)
    except ValidationError as exc:
        raise HTTPException(422, "Invalid trivia answer key.") from exc
    data = clip.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Recording exceeds the upload limit.")
    try:
        transcript = inference.transcribe(data)
    except inference.BadClip as exc:
        raise HTTPException(422, str(exc)) from exc
    try:
        return inference.judge(question, transcript)
    except inference.OllamaTimeout as exc:
        raise HTTPException(504, "The judge couldn't finish in time. You can mark this answer manually.") from exc
