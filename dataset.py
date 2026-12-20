
import os
import hashlib
from tqdm import tqdm


# ==========================================
# CONFIGURATION
# ==========================================

import tomllib
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "config.toml"

with open(CONFIG_PATH, "rb") as file:
    config = tomllib.load(file)

SCAN_DIRS = [
    Path(folder).expanduser()
    for folder in config["scan_dirs"]
]

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".cache",
    ".ssh",
    ".gnupg",
    ".aws",
    ".kube",
    ".ollama"
}


# ==========================================
# CHECK IF FILE IS READABLE
# ==========================================

def is_readable(filepath):

    try:
        has_content = False

        with open(filepath, "r", encoding="utf-8-sig") as file:

            while True:

                block = file.read(64 * 1024)

                if not block:
                    break

                if "\x00" in block:
                    return False

                if block.strip():
                    has_content = True

        return has_content

    except (UnicodeDecodeError, PermissionError, OSError):
        return False


# ==========================================
# DISCOVER FILES
# ==========================================

def discover_files():

    candidate_files = []
    readable_files = []

    total_size = 0
    readable_size = 0
    scanned = 0

    print("\nScanning configured directories:\n")

    for folder in SCAN_DIRS:
        print(f" - {folder}")

    def handle_error(error):
        tqdm.write(
            f"Cannot access: {error.filename}"
        )

    # --------------------------------------
    # PHASE 1: FIND ALL FILE PATHS
    # --------------------------------------

    print("PHASE 1: Discovering files...\n")

    with tqdm(
        desc="Discovering",
        unit="file"
    ) as progress:

        for scan_dir in SCAN_DIRS:

            if not scan_dir.is_dir():
                print(f"Directory not found: {scan_dir}")
                continue

            for root, dirs, files in os.walk(
                scan_dir,
                topdown=True,
                onerror=handle_error,
                followlinks=False
            ):

                dirs[:] = [
                    d for d in dirs
                    if d not in SKIP_DIRS
                    and not os.path.islink(os.path.join(root, d))
                ]

                for filename in files:

                    filepath = os.path.join(root, filename)

                    progress.update(1)

                    if os.path.islink(filepath):
                        continue

                    try:
                        if os.path.isfile(filepath):
                            file_size = os.path.getsize(filepath)

                            candidate_files.append(os.path.abspath(filepath))
                            total_size += file_size
                            scanned += 1

                    except OSError:
                        continue



    print(f"\nDiscovered {scanned} candidate files.\n")

    # --------------------------------------
    # PHASE 2: CHECK READABLE FILES
    # --------------------------------------

    print("PHASE 2: Checking readable files...\n")

    for filepath in tqdm(
        candidate_files,
        desc="Checking",
        unit="file"
    ):

        if is_readable(filepath):
            readable_files.append(filepath)
            readable_size += os.path.getsize(filepath)

    # Remove duplicate paths
    readable_files = sorted(set(readable_files))

    # --------------------------------------
    # SCAN REPORT
    # --------------------------------------

    print("\n========== SCAN COMPLETE ==========")
    print(f"Files discovered:       {scanned}")
    print(f"Readable text files:    {len(readable_files)}")
    print(f"Skipped files:          {scanned - len(readable_files)}")

    print("-----------------------------------")
    print(f"Total size scanned:     {format_size(total_size)}")
    print(f"Readable files size:    {format_size(readable_size)}")
    print("===================================\n")

    return readable_files


# ==========================================
# LOAD ONE FILE AT A TIME
# ==========================================

def load_file(filepath):

    try:

        with open(filepath, "rb") as file:
            raw_content = file.read()

        content = raw_content.decode("utf-8-sig")

        if not content.strip() or "\x00" in content:
            return None

        file_hash = hashlib.sha256(raw_content).hexdigest()

        return {
            "filename": os.path.basename(filepath),
            "path": os.path.abspath(filepath),
            "content": content,
            "file_hash": file_hash
        }

    except (UnicodeDecodeError, PermissionError, OSError):
        return None

def format_size(size_bytes):

    for unit in ["B", "KB", "MB", "GB", "TB"]:

        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"

        size_bytes /= 1024

    return f"{size_bytes:.2f} PB"