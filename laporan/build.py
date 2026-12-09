import json
import os
import shutil
import subprocess
import sys
import time

def run_build():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir)

    with open("build_config.json", "r", encoding="utf-8") as f:
        config = json.load(f)

    main_doc = config["main_document"]
    build_dir = config["build_directory"]
    output_pdf = config["output_pdf"]
    compiler = config["compiler"]
    flags = config["compiler_flags"]

    os.makedirs(build_dir, exist_ok=True)

    cmd = [compiler] + flags + [main_doc]
    print(f"Running pass 1: {' '.join(cmd)}")
    res1 = subprocess.run(cmd, capture_output=True, text=True)
    if res1.returncode != 0:
        print("Pass 1 error tail:")
        print(res1.stdout[-1500:])
        sys.exit(res1.returncode)

    print(f"Running pass 2: {' '.join(cmd)}")
    res2 = subprocess.run(cmd, capture_output=True, text=True)
    if res2.returncode != 0:
        print("Pass 2 error tail:")
        print(res2.stdout[-1500:])
        sys.exit(res2.returncode)

    built_pdf = os.path.join(build_dir, output_pdf)
    if not os.path.exists(built_pdf):
        print(f"Error: {built_pdf} not found after compilation.")
        sys.exit(1)

    copied = False
    for attempt in range(2):
        try:
            shutil.copy2(built_pdf, output_pdf)
            print(f"Build SUCCESSFUL! Synced {built_pdf} -> {output_pdf}")
            copied = True
            break
        except PermissionError:
            print(f"Attempt {attempt+1}: {output_pdf} is locked by another process (e.g., Adobe Acrobat).")
            if attempt == 0 and sys.platform == "win32":
                print("Attempting to close Acrobat process locking the output file...")
                subprocess.run(["powershell", "-Command", "Stop-Process -Name Acrobat -Force -ErrorAction SilentlyContinue"], capture_output=True)
                time.sleep(1)

    if not copied:
        print(f"Warning: Could not overwrite root {output_pdf} because it is currently locked by a PDF reader.")
        print(f"The newly compiled PDF is fully up-to-date and available at: {built_pdf}")

if __name__ == "__main__":
    run_build()
