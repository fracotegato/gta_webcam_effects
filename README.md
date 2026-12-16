# GTA Webcam Effects

Standalone project, separate from Webcam Memes. Main entry point: **gta.py**.
It does not import files from `webcam_memes` or `disappear/local_app`.

## Quick start

On this PC use **AVVIA_GTA.bat**, or open PowerShell in the project folder
and run:

```powershell
.\.venv\Scripts\python.exe -B gta.py
```

The menu appears before the camera is opened:

| Key | Mode |
|---|---|
| `1` | WASTED Webcam: slow-motion replay, WASTED caption, audio and respawn. |
| `2` | WANTED Webcam: stars, minimap, scan, WANTED photo and police. |
| `3` | VICE MODE AI Webcam - in progress: a single shot transformed through OpenAI. |
| `4` | VICE Local - GPU - in progress: continuous AI video with a free prompt. |

You can also choose with the mouse. `Q` / `ESC` in the menu cancel the start.
To start a mode directly: `gta.py --mode wanted`
(values: `wasted`, `wanted`, `vice`, `vice_local`).

## Installation

Windows, a webcam and OBS Studio with OBS Virtual Camera are required.
To recreate the main environment with `uv` and Python 3.13:

```powershell
.\SETUP_GTA.ps1
```

Or create a Python 3.13 virtualenv and install `requirements.txt` with pip.
Audio uses `pygame` if available, otherwise `ffplay` on the PATH.
On the current computer ffplay is available. The VICE Local worker uses
a separate Python 3.10 environment in `.vice-local/`: this runtime and its
downloaded models are excluded from Git. To recreate it, use
`SETUP_VICE_LOCALE.ps1`, which downloads the missing dependencies and models.
Do not install the GPU dependencies in the main environment.

## Virtual camera and controls

Start GTA Webcam Effects first, then select **OBS Virtual Camera** in
Teams, Zoom, Discord or Meet. Do not start the Virtual Camera from the OBS
interface at the same time: only one process at a time can control it.

The webcam request stays 1280x720 MJPEG; the preview and the OBS output are
960x540 with a 30 FPS limit. Capture keeps only the most recent frame,
as in the previous version. The actual FPS depends on the webcam and the effect.

In all modes: `M` or the **Flip** button mirrors the webcam,
`F` toggles fullscreen, `Q` / `ESC` quit. `SPACE` and `R` control
the effect as explained below. Buttons and hints stay only in the
preview; OBS receives the clean video. To change mode, restart gta.py.

## Effects

### WASTED Webcam

Select **WASTED Webcam**, or press `1` in the menu. Press **SPACE** with
the preview active: an impact starts a short replay of the webcam at 22% of
the speed, with a zoom toward the face, cinematic tilt, black and white,
vignetting and black bars. **WASTED** appears in red, with a different
ironic phrase on each activation. After about 5.25 seconds a short digital
**RESPAWN** transition automatically returns to the live video.

The **IT / ENG** button at the top right of the preview, or the `L` key,
switches the language of the phrases under **WASTED** between Italian and English, even
during a sequence. The initial language is Italian; the WASTED caption stays the same.

`SPACE` during a sequence does not restart it; `R` cancels it immediately.
`M` toggles the mirror (cancelling any active sequence), `F` toggles
fullscreen and `Q` / `ESC` quit. It also works on OBS Virtual Camera.
The flip mirrors the whole scene, including WASTED, the phrases and RESPAWN.
Hints and the Flip button are visible only in the preview.
If the face is not detected, the zoom uses the center of the frame.

The replay keeps about 0.8 seconds of downscaled frames exclusively
in RAM; it does not record files and frees the images on reset/respawn. The face
is analyzed on a separate worker, using the model already included.
The audio `assets/wasted.mp3` accompanies the impact;
if the audio is not available the visual effect keeps working.
The graphics are generated locally. Modules: `wasted_effect.py`
and `webcam_wasted.py`; the texts can be customized in the `REASONS` (Italian)
and `REASONS_EN` (English) lists, keeping the translations in the same order.

### WANTED Webcam

Select **WANTED Webcam**, or press `2`. The webcam stays live with
five white stars at the top right (`assets/whitestar.png`) and the map
at the bottom left (`assets/map.png`), always present.

**SPACE** starts the wanted mode: the stars switch instantly from
white to yellow using `assets/yellowstar.png`, one every 1.6 seconds.
Each new yellow star blinks for 2 seconds. Once all five stars are reached,
they all blink together, in sync, for 3 seconds; then they stay
solid yellow. At the fifth
star (about 8 seconds) a scan of the person starts, lasting about a second.
A frame is captured in RAM and the most recently detected face
appears cropped in a square box on the right. The whole box
(photo, border, background and caption) performs a continuous, smooth
zoom-in/zoom-out, with a cycle of about 1.8 seconds and an amplitude of 8%, keeping
its own center fixed. The **WANTED** caption blinks under the photo;
red and blue glows move between the corners and edges of the screen.

The photo stays fixed while the webcam keeps moving. It is not saved
to disk. If a face detection is missing, the last known position
or a center crop is used. `assets/gtapolice.mp3` starts only when
all five stars are yellow (about 8 seconds after **SPACE**) and plays
in a loop until the mode is turned off, `R` is pressed or the app quits.
Press **SPACE** again, or `R`, to
reset the search, delete the photo and return to the five white stars.
Stars and map stay visible; the Flip button or the `M` key mirror
the whole scene, including captions, stars, map and WANTED photo, both in
the preview and on OBS Virtual Camera. Module: `wanted_effect.py`.

### VICE MODE AI Webcam

Select **VICE MODE AI Webcam - in progress**, or press `3`. **SPACE** takes a
photo at the resolution captured by the camera and sends it directly to the OpenAI
images API. The prompt asks for
a polished illustration in the style of GTA artwork/loading screens, preserving face,
hair, expression, clothes, pose, proportions and position in the photo.

While generating, the webcam keeps working; the preview
shows the waiting time. When the image arrives, a dissolve of about
2 seconds goes from the original shot to the generated version. The result
stays an **illustrated photograph**, not a real-time video filter.
It also appears on OBS Virtual Camera, with no progress captions on the video.

`SPACE` while waiting does not send further requests. When the result is ready,
`SPACE` takes a new photo. **R** returns to the webcam immediately and discards the
result of any previous requests; `M` toggles the mirror and resets
the transformation, `F` toggles fullscreen and `Q` / `ESC` quit.
Cancelling the display does not cancel a generation already received by the
server: the result is ignored and the app waits for the request to finish
before sending another one. Each new shot sent uses your API account.

The key is read from **OPENAI_API_KEY** in the environment. Alternatively,
copy `.env.example` to `.env` in the app folder and enter it there.
If it is not configured, a masked field appears when the mode starts:
the key entered stays in memory for the session. `.env` is excluded from Git.
Do not put the key in the Python files. The optional settings are
`OPENAI_IMAGE_MODEL` (default `gpt-image-2`) and `OPENAI_IMAGE_QUALITY`
(default `high`; possible values `low`, `medium`, `high`, `auto`). The requested output
is `1536x864`. No automatic paid retries are performed.

It needs Internet and an OpenAI project enabled for image generation, with
enough credit/limits. Key, network, permission or quota errors appear
in the preview. Changes to the key, model or quality require restarting
the app. The photo and the result stay in RAM for the duration of the request and
of the effect, and are not saved automatically.
The request uses [the official Images Edit endpoint](https://developers.openai.com/api/reference/resources/images/methods/edit).
Modules: `vice_openai.py`, `vice_ai_effect.py`, `webcam_vice_ai.py`.

Both modes use `M` for the mirror, `F` for fullscreen,
`Q` / `ESC` to quit. Keys and buttons require the preview to be active.
The result is also published to the virtual camera; the command hints
appear only in the preview. WANTED analyzes the face locally
on a separate worker. VICE AI does not load the MediaPipe models: it generates a
single image online only after the shot requested by the user.
Modules: `webcam_neon.py`, `gta_webcam_effects.py`, `neon_scene.py`.

### VICE Local - GPU (experimental)

Selection **4** continuously transforms new frames on the GPU,
using StreamDiffusion, SD-Turbo and Tiny Autoencoder. The webcam stays live.
The AI worker uses a separate Python 3.10 environment in `.vice-local/`, without
changing the dependencies of the other modes. Windows x64,
an NVIDIA CUDA GPU with enough memory and compatible drivers are required. The local
test was run on an **RTX 4070 SUPER with 12 GB** with xformers;
TensorRT is not used.

On this computer the runtime is already installed. To repeat the installation,
you need `uv`, `git`, Internet and several GB free. Open PowerShell in the
app folder and run:

```powershell
.\SETUP_VICE_LOCALE.ps1
```

The script installs Python and libraries only in `.vice-local/`, downloads the
public models from Hugging Face and measures performance with an image
already present in the project. The folder is excluded from Git. The setup is the only
step that downloads models: during use the worker loads them from the local cache
in offline mode. It does not require an OpenAI key and does not send photos
or video to an online service.

Start `gta.py` as usual, choose **4 - VICE Local - GPU** and wait for
the initial model loading. Meanwhile the preview stays live.

The **What do you want to become?** panel also opens: write in the text field
the style, character or setting you want to get. The initial prompt
is the GTA one; the custom text replaces it completely.
For example: `A cyberpunk portrait with neon lights`, `A watercolor painting`
or `A comic book superhero with bold black outlines`.

The text is applied automatically after about **0.65 seconds without
typing**. You can also press **Enter** or **Apply** to send it immediately;
**Shift+Enter** inserts a new line. Use **Start effect** in the panel
or SPACE in the preview to start the transformation. You can keep
rewriting the prompt while the video is active, without restarting the app or
reloading the model. The **Restore GTA** button restores the initial
description. The panel also includes the strength selector.

Prompts that are empty or longer than 1000 characters are not applied: the
last accepted text stays valid. Prefer short descriptions in English, because
the model has a limited text context. The model interprets the
description and combines it with the webcam; the exact match depends on
the image, the text and the chosen strength. It is not a chat assistant.
Text and settings stay only in the session. If you close the panel,
the video continues: press **P in the preview** to reopen it.

| Key | Action |
|---|---|
| `SPACE` | Turns the continuous transformation on/off, with a gradual fade-in. |
| `1` / `2` / `3` | Light / medium / strong strength; medium initially. |
| `P` | Reopens the panel to edit the prompt. |
| `R` | Turns off and discards in-progress results. |
| `M` | Mirror ON/OFF. |
| `F` | Fullscreen ON/OFF. |
| `Q` / `ESC` | Quits and frees the GPU process, webcam and OBS. |

The internal generation is `512x320`; the image is fitted while keeping
the framing and sent to OBS at the configured video resolution. Camera
and AI work separately: only the latest waiting frame is kept,
without accumulating a queue of old frames. Commands and timings appear
only in the local preview. A GPU error restores the original video;
the technical details are in `.vice-local/worker.log`.

The check on 17 November 2026 measured about **17 AI frames/s** and
**73 ms median latency** in the full pipeline with the app's Python
and a moving test image. GPU inference took about
49 ms. These are lab measurements, not a guarantee for every webcam or with
other programs on the GPU. The video output can update more often than the
AI results available.

This test favors motion and low delay: the result can
soften or alter the face and flicker between frames. Face fidelity
and the GTA style still need refinement; it does not reach the quality of the
shot processed by OpenAI. Try the three strengths to compare stability
and transformation. The previous mode **3 - VICE MODE AI Webcam** remains
available for transforming a single photo.

References: [StreamDiffusion](https://github.com/cumulo-autumn/StreamDiffusion),
[SD-Turbo](https://huggingface.co/stabilityai/sd-turbo),
[Tiny Autoencoder](https://huggingface.co/madebyollin/taesd).
Modules: `vice_local_engine.py`, `vice_local_worker.py`, `vice_local_client.py`,
`vice_local_settings.py`, `vice_prompt_panel.py`, `webcam_vice_local.py`.
The prompt field updates the text embeddings with `update_prompt`, as in
the [realtime img2img demo](https://github.com/cumulo-autumn/StreamDiffusion/tree/main/demo/realtime-img2img),
on the separate GPU worker; results from the previous prompt are discarded.
The panel controls do not appear in the OBS video.
Isolated dependencies in `requirements-vice-local.txt`.


## Files and resources

`gta.py` is the main entry point; `gta_menu.py`, `gta_camera.py` and
`gta_tracking.py` handle the menu, capture and local face analysis.
The effect modules keep the previous behavior.

- `assets/`: stars, map, WASTED and police audio, VICE resources.
- `assets/gta6wallps/`: the whole wallpaper folder transferred from the original project.
- `assets/benchmark_input.jpg`: shared image used only for the benchmark.
- `face_landmarker.task` and `models/`: local copies of the required models.
- `.env`: personal OpenAI configuration, transferred, excluded from Git.
- `.venv/`: the app environment, excluded from Git.
- `.vice-local/`: Python, GPU libraries and model cache, excluded from Git.

Resource paths depend on the scripts' folder, not on the working
directory. The shared components are standalone copies; there is no need to
start Webcam Memes or other projects.

## Privacy

WASTED, WANTED and VICE Local process the frames locally. VICE MODE AI
sends OpenAI a single photo only after SPACE, using the configured
key. The continuous webcam is not sent to the API. Photos and results
are not saved automatically. Apps that receive OBS Virtual Camera
may apply their own terms and policies to the video.

## Verification

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
```

The automated tests do not activate the webcam, do not play audio and do not use
API credits. GPU benchmarks are separate from the tests.
