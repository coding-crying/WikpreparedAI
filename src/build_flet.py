import os
import sys
import subprocess
import shutil

def run_command(command, cwd=None):
    print(f"Running: {command}")
    subprocess.check_call(command, shell=True, cwd=cwd)

def main():
    print("--- Building Portable Flet App ---")
    
    # Check dependencies
    print("Ensuring checks...")
    try:
        import flet
        import PyInstaller
    except ImportError:
        print("Installing build tools...")
        run_command(f"{sys.executable} -m pip install flet pyinstaller")

    # Clean previous build
    current_dir = os.path.dirname(os.path.abspath(__file__))
    dist_dir = os.path.join(current_dir, "dist")
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)

    # Build Command
    # flet pack automatically handles:
    # 1. Bundling the Flet client so no internet is needed on first run
    # 2. Icon packaging
    # 3. Hidden console
    print("Packaging with Flet...")
    
    # Note: --add-data is not strictly needed for the python script itself, 
    # but if we had assets (images) we would add them here.
    cmd = "flet pack flet_app.py --name WikiAI_Portable --icon icon.png"
    
    # We need to manually handle 'backend.py' dependency if it wasn't a module, 
    # but PyInstaller usually finds imports. 
    # Just in case, we add --hidden-import for dynamic loads if any.
    
    try:
        run_command(cmd, cwd=current_dir)
        print(f"\nSUCCESS! Executable is in: {os.path.join(dist_dir, 'WikiAI_Portable')}")
        print("This executable is STANDALONE. It runs without Python installed.")
        print("Note: To run on Windows, you must build this on Windows. To run on Linux, build on Linux.")
    except Exception as e:
        print(f"Build Failed: {e}")
        print("Try running: 'flet pack flet_app.py -v' manually to debug.")

if __name__ == "__main__":
    main()
