import os
import sys
import subprocess
import shutil
import platform

def run_command(command, cwd=None):
    print(f"Running: {command}")
    subprocess.check_call(command, shell=True, cwd=cwd)

def main():
    print("--- Building WikiAI GUI Portable ---")
    
    # 1. Create Build Directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    build_dir = os.path.join(base_dir, "build_gui_temp")
    
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)
    os.makedirs(build_dir)
    
    print(f"Created build directory: {build_dir}")

    # 2. Copy Source Script
    shutil.copy("wikiai_gui.py", os.path.join(build_dir, "wikiai_gui.py"))
    
    # 3. Create 'requirements.txt'
    requirements = [
        "customtkinter",
        "packaging",
        "libzim",
        "strip-tags",
        "llama-cpp-python"
    ]
    
    with open(os.path.join(build_dir, "requirements.txt"), "w") as f:
        f.write("\n".join(requirements))

    # 4. Install Dependencies
    print("\n--- Installing Dependencies ---")
    for req in requirements:
        print(f"Installing {req}...")
        run_command(f"{sys.executable} -m pip install {req}")

    print("Installing pyinstaller...")
    run_command(f"{sys.executable} -m pip install pyinstaller")
    
    # 5. Run PyInstaller
    print("\nBundling executable...")
    # --noconsole : Don't show terminal window
    # --collect-all customtkinter : Required for themes/fonts
    cmd = (
        f"{sys.executable} -m PyInstaller "
        f"--name WikiAI_GUI "
        f"--onefile "
        f"--clean "
        f"--noconsole "
        f"--collect-all llama_cpp "
        f"--collect-all libzim "
        f"--collect-all customtkinter "
        f"wikiai_gui.py"
    )
    
    run_command(cmd, cwd=build_dir)
    
    # 6. Post-Build
    dist_dir = os.path.join(build_dir, "dist")
    executable_name = "WikiAI_GUI.exe" if platform.system() == "Windows" else "WikiAI_GUI"
    final_path = os.path.join(dist_dir, executable_name)
    
    if os.path.exists(final_path):
        print(f"\nSUCCESS! GUI Executable created at:\n{os.path.abspath(final_path)}")
        print("\nNext Steps:")
        print("1. Copy 'WikiAI_GUI' to your USB drive.")
        print("2. Ensure .gguf and .zim files are present.")
    else:
        print("\nError: Executable not found. Build might have failed.")

if __name__ == "__main__":
    main()
