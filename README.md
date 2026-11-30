# Virtual Quiz Bowl for Windows

Listen to the question, beat the buzzer, and see how many you can get right. The first Windows beta includes 18 single-player trivia packs covering general knowledge, science, and cars. You can also import your own question set.

**[Download the Windows x64 installer · Beta 1](https://github.com/sukritganesh/VirtualQuizBowl/releases/download/v0.1.0-beta.1/Virtual-Quiz-Bowl-0.1.0-beta.1-Windows-x64-Setup.exe)** · [Release notes](https://github.com/sukritganesh/VirtualQuizBowl/releases/tag/v0.1.0-beta.1)

## Install and play

1. Download the installer above on a 64-bit Windows 10 (22H2) or Windows 11 PC. If you’re on the release page, open **Assets** and choose the file ending in `Windows-x64-Setup.exe`.
2. Open the downloaded file and follow the setup prompts. It installs for your Windows account. This beta is unsigned, so Windows may show an unknown-publisher notice. If the installer needs Microsoft Edge WebView2, it will download it during setup.
3. Launch **Virtual Quiz Bowl** from the finish screen or the Windows Start menu. You can play immediately with Windows voices and manual scoring.

![Virtual Quiz Bowl installer welcome screen with the game’s blue buzzer](docs/windows-installer.png)

## Play your first round

On Home, choose **Browse → Science → Astronomy → The Night Sky**, then **Play**. It’s an eight-question round. You can use the on-screen buttons or these shortcuts.

| When | What to do |
| --- | --- |
| The host finishes reading | Choose **Buzz in** (`A`) within five seconds. Buzzing gives you another five seconds to answer. |
| You’ve decided on your answer | Choose **Reveal answer** (`R`). With manual scoring, compare your answer with the key and choose **Correct** (`C`) or **Incorrect** (`I`). A correct answer earns five points. |
| You want to skip a question | Choose **Reveal & pass** (`R`) before buzzing. A pass or a missed buzz earns zero points. |
| You’ve scored the question | Choose **Next question** (`N`), or **View results** after the last one. |

Use **Menu** to pause. In **Settings** you can change the host and adjust music and narration separately. Open Settings from Home and expand **Sound effects** to try a new buzzer. Previews mute the menu music while you listen. The speaker button mutes all game audio. To play a pack from your PC, choose **Import JSON** on Home.

## Let the game score spoken answers

Spoken scoring uses your microphone and processes your answer on your PC. It needs an NVIDIA GPU with a CUDA 12-compatible driver, an internet connection for the initial download, and about **20 GB of free space** for the models, libraries, and setup files. Manual scoring works without a microphone or an NVIDIA GPU.

1. On Home, choose **Set up local AI**. The game installs its tools and downloads the models for narration (Kokoro), transcription (Whisper), and judging (Qwen through Ollama). It can reuse Ollama if it’s already installed.
2. Choose **Play** for a manual round while setup runs. Return to Home to see progress. If you close the game, setup stops and reuses completed downloads the next time you open it.
3. When **Use local AI to score my spoken answers** appears, leave it checked, choose **Play**, and allow microphone access. Buzz in and speak. Choose **Submit answer** (`R`) to finish early, or let the five-second timer submit it. The result shows what the game heard and how it scored your answer.

Once the default models are installed, they work offline. To score a round yourself again, clear the spoken-scoring checkbox before pressing **Play**.

### If something goes wrong

| What you see | What to try |
| --- | --- |
| AI setup stops | Check your connection and free space, then choose **Retry setup** on Home. For more detail, paste `%LOCALAPPDATA%\com.triviamate.virtualquizbowl` into File Explorer and open `ai-setup.log`. |
| The microphone is unavailable | Search Windows Settings for **Microphone privacy settings** and allow desktop apps to access your microphone. You can also clear the spoken-scoring checkbox and start a manual round. |
| The host can’t read a question | Choose **Retry voice**, or read the question and choose **I've read it** to open the buzzer. |
| Scoring times out | Choose **Mark manually** to finish the question yourself. If **Retry scoring** appears, it reuses the same recording. |

[Report a beta issue](https://github.com/sukritganesh/VirtualQuizBowl/issues). Include your Windows version, the question pack, and what you did just before the problem appeared.

### Optional narrator packs

**Settings → Host voice** lets you hear a sample and choose a voice. Windows voices are available before AI setup. The default AI pack includes Kokoro with Liam. Piper, Pocket and Qwen narration are additional model packs. To add one to an installed AI-capable beta, close the game, open PowerShell, and run the following with the desired engine name. Qwen's optional runner build also requires Git, CMake and Visual Studio C++ build tools.

```powershell
$gameInstall = "$env:LOCALAPPDATA\Virtual Quiz Bowl"  # Adjust if you chose another location.
$gameData = "$env:LOCALAPPDATA\com.triviamate.virtualquizbowl"
$env:VQB_MODELS_DIR = Join-Path $gameData 'models'
Set-Location -LiteralPath $gameInstall
& "$gameData\runtime\venv\Scripts\python.exe" -m api.prepare_narration piper
```

## Test a local desktop build

In builds after Beta 1, choose **Settings → Fullscreen** from Home or the pause menu to fill your monitor. **Alt+Enter** switches between fullscreen and windowed play, even during a question. The game remembers your choice when you close it.

On Windows x64 install [Node.js 24+](https://nodejs.org/), [Rust stable MSVC](https://rustup.rs/), Microsoft's C++ build tools with the **Desktop development with C++** workload and Windows SDK, and [WebView2](https://developer.microsoft.com/en-us/microsoft-edge/webview2/). Open a new terminal so `cargo` is on PATH. These prerequisites are for contributors building the app.

```powershell
npm ci
npm run dev
```

This compiles the current checkout and opens **Virtual Quiz Bowl · Local**. Close it before rebuilding. It has its own app identity, preferences, and AI data at `%LOCALAPPDATA%\com.triviamate.virtualquizbowl.local`. Local builds can also use an existing checkout's prepared `.venv` and `.models` through **Set up local AI**. Change code or add question packs, close the local app, and run the same command again.

```powershell
npm test
npm run build
```

The build produces the Windows installer under `src-tauri/target/release/bundle/nsis/`. For backend changes, run `python -m unittest api.test_answers api.test_narration` in an environment with `api/requirements.txt` installed. The [30-question comparator](benchmarks/spoken-answers/README.md) covers answer judging. Beta builds and PR artifacts are for testing. The owner explicitly decides when to tag and publish a GitHub Release.
