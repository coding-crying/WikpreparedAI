# WikiPreparedAI - Offline Survival Assistant

This folder contains the source code and build tools for the standalone, offline AI search engine designed for the WikiPrepared USB stick.

## 📁 Structure

*   **`bins/`**: Contains the compiled executable.
    *   `WikiAI_GUI`: The Linux executable (Ready to run).
*   **`src/`**: Source code for developers.
    *   `wikiai_gui.py`: The main Python application (CustomTkinter + llama.cpp).
    *   `build_gui.py`: The build script to create the executable.
    *   `requirements.txt`: Python dependencies.

## 🚀 How to Run (End User)

1.  Copy `WikiAI_GUI` to your USB stick.
2.  Ensure your USB stick has:
    *   A Wikipedia ZIM file (e.g., `wikipedia_en_all.zim`).
    *   An AI Model file (e.g., `qwen2.5-1.5b-instruct-q4_k_m.gguf`).
3.  Double-click `WikiAI_GUI` to launch.

## 🛠️ How to Build (Developer)

To build the executable for your platform (Windows, Mac, or Linux), follow these steps on that specific OS:

1.  **Install Python 3.10+**
2.  **Open a terminal in `src/`**
3.  **Run the build script:**
    ```bash
    python build_gui.py
    ```
4.  The new executable will appear in `src/dist/`.

## 📦 Requirements

*   Python 3.10+
*   `customtkinter`
*   `llama-cpp-python`
*   `libzim`
*   `strip-tags`
*   `pyinstaller`
