# WikiPreparedAI — Offline Survival Assistant

**Explore your offline Wikipedia library with a local AI model.**

[![Status: experimental](https://img.shields.io/badge/status-experimental-amber)](https://github.com/coding-crying/WikpreparedAI)
[![Website](https://img.shields.io/badge/website-wikiprepared.com-15803d)](https://www.wikiprepared.com)

[WikiPrepared USB builder](https://github.com/coding-crying/WikiPrepared) · [Report an issue](https://github.com/coding-crying/WikpreparedAI/issues)

This is the public experimental AI companion to WikiPrepared: source code and build tools for a standalone assistant designed to travel with an offline knowledge library on a USB stick.

## Status

This repository does not currently publish versioned GitHub releases. The executable in `bins/` is a development artifact, not a signed, verified release. Platform support and packaging still need validation.

AI answers can be wrong. Check the original articles and use qualified guidance for medical or other safety-critical decisions. This is a reference aid, not an emergency service.

## What you need

- A Wikipedia ZIM archive.
- A compatible local GGUF model, such as `qwen2.5-1.5b-instruct-q4_k_m.gguf`.
- Enough storage for both files; memory needs depend on the model and configuration.

Content and models are separate from the application and retain their own licenses. Download them before relying on the stick without internet.

## Source layout

- `src/wikiai_gui.py` — CustomTkinter interface.
- `src/backend.py` — backend source.
- `src/flet_app.py` and `src/webview_app.py` — alternative interface implementations.
- `src/build_gui.py` — CustomTkinter executable build script.
- `src/build_flet.py` — alternative build script.
- `src/requirements.txt` — development dependencies.
- `bins/` — existing executable artifacts.

## Build the CustomTkinter app

Use Python 3.10+ and build on the operating system you intend to run. Native dependencies may require additional platform build tools. Building successfully does not establish cross-platform support.

From a checkout, create and activate a virtual environment, then run:

```bash
cd src
python build_gui.py
```

The script installs dependencies and PyInstaller into the active Python environment. It recreates `src/build_gui_temp/`, so do not keep your own files there.

The output is under **`src/build_gui_temp/dist/`** (`WikiAI_GUI.exe` on Windows, `WikiAI_GUI` otherwise).

Copy the executable to a test USB with your ZIM and GGUF files. Confirm file discovery, opening source articles, and disconnected operation on your target machine before relying on it.

## Feedback

If something breaks, include your OS, Python version or executable source, model name, and steps to reproduce in an issue. Remove personal information from logs. Small, reproducible reports are more useful than “it doesn't work.”

## Licensing

This repository does not yet include an explicit project license. Public source visibility alone does not grant an open-source license; licensing needs to be clarified before redistribution. Dependencies, models, and Wikipedia content have their own terms.
