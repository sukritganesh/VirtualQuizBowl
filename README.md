# Virtual Quiz Bowl for Windows

Play single-player buzzer trivia in an installed Windows app. Built-in question packs, manual scoring, music, and Windows voices are available on first launch. Optional local AI adds a spoken host, speech recognition, and answer judging.

## Install the Windows beta

1. On a Windows x64 PC with Windows 10 22H2 or Windows 11, download the `Virtual Quiz Bowl_0.1.0-beta.1_x64-setup.exe` installer. For a beta PR, sign in to GitHub, open its **Windows beta installer** workflow run, download the **Virtual-Quiz-Bowl-Windows-x64** artifact, and extract the ZIP. Owner-published versions appear under [GitHub Releases](https://github.com/sukritganesh/VirtualQuizBowl/releases).
2. Run the installer, choose the install location, and launch **Virtual Quiz Bowl** from Start. Setup installs for the current user and can download Microsoft Edge WebView2 if the runtime is missing. This first beta is unsigned.
3. On Home, choose **Browse**, select a question pack, and press **Play**. Buzz, reveal the answer, and mark it correct or incorrect yourself. Use **Import JSON** to open a pack from your PC.

![The Windows installer welcome screen](docs/windows-installer.png)

### Enable spoken answer scoring

On Home, choose **Set up local AI**. Allow about 20 GB of free space for runtime libraries, downloads and caches, and use an NVIDIA GPU with a CUDA 12-compatible driver. The download size depends on what is already installed. Whisper's weights are about 1.6 GB and the Qwen judge is about 2.5 GB, plus Kokoro voices and native runtime libraries. Manual play works on PCs without NVIDIA graphics.

The app shows the current step on Home. Play a manual round while setup runs. Returning to Home shows the latest status. Closing the game stops its workers. Reopening it continues setup using completed files. After a failure, use **Retry setup**. Once ready, leave **Use local AI to score my spoken answers** checked, press **Play**, and allow microphone access. Try a practice question to check that you can hear the host, record an answer, and see a transcript and verdict. Audio is processed on this PC. Once setup is complete the default models can be used offline.

The app manages its Python environment, downloads Kokoro and Whisper, and reuses a running local Ollama server or starts its own. If needed it downloads the Windows Ollama runtime and pulls the judge. App-owned files and `ai-setup.log` live in `%LOCALAPPDATA%\com.triviamate.virtualquizbowl`. Ollama manages its model cache separately. If the mic is unavailable, check **Windows Settings → Privacy & security → Microphone** and allow desktop apps access. Manual scoring remains available.

### Narrators

**Settings → Host voice** lets you hear a sample and choose a voice. Windows voices are available before AI setup. The default AI pack includes Kokoro with Liam. Piper, Pocket and Qwen narration are additional model packs. To add one to an installed AI-capable beta, close the game, open PowerShell, and run the following with the desired engine name. Qwen's optional runner build also requires Git, CMake and Visual Studio C++ build tools.

```powershell
$gameInstall = "$env:LOCALAPPDATA\Virtual Quiz Bowl"  # Adjust if you chose another location.
$gameData = "$env:LOCALAPPDATA\com.triviamate.virtualquizbowl"
$env:VQB_MODELS_DIR = Join-Path $gameData 'models'
Set-Location -LiteralPath $gameInstall
& "$gameData\runtime\venv\Scripts\python.exe" -m api.prepare_narration piper
```

## Test a local desktop build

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

## Play a round

Home and Settings each alternate between two music tracks with a random opener. The pause menu shares the Settings tracks. Returning to either playlist resumes it where you left off. Voice and sound previews temporarily mute the music. Open **Settings** from home or the pause menu to adjust **Music volume** and **Narration volume** separately or preview the host voices. From home, expand **Sound effects** to choose and preview the buzzer, correct, incorrect, and time’s-up sounds. The app remembers your choices. The speaker button mutes all game audio, and questions highlight silently when narration is muted.

| Key | Button | When to use it |
| --- | --- | --- |
| A | Buzz in | Within five seconds after the host finishes. Buzzing starts a fresh five-second answer window. |
| R | Submit answer / Reveal answer | Finish recording early in AI mode, or reveal the key in manual mode. Before buzzing, **Reveal & pass** forfeits the question. |
| C / I | Correct / Incorrect | Mark an answer when using manual grading. Correct earns five points. |
| N | Next question / View results | After scoring, advance to the next question or the final score. |

At the answer deadline, the recording ends and the game checks the answer. The first verdict can take longer while the GPU libraries and judge load. Judging time is outside both clocks. Missing the buzzer scores zero and counts as **Never buzzed**. Open Menu to pause or quit. If narration is unavailable, choose **I've read it** to start the buzzer clock yourself.
