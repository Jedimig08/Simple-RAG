
import os
import hashlib
import re
from tqdm import tqdm


# ==========================================
# CONFIGURATION
# ==========================================

import tomllib
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "config.toml"
PROJECT_DIR = Path(__file__).resolve().parent
INDEX_MANIFEST_PATH = PROJECT_DIR / "index_manifest.txt"

with open(CONFIG_PATH, "rb") as file:
    config = tomllib.load(file)

SCAN_DIRS = [
    Path(folder).expanduser()
    for folder in config["scan_dirs"]
]

CACHE_TOOLCHAIN_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".cache",
    "cache",
    "caches",
    ".cargo",
    ".rustup",
    ".npm",
    ".nvm",
    ".sdkman",
    ".gradle",
    ".m2",
    ".local",
    "site-packages",
    "dist-packages",
    "target",
    "build",
    ".tox",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
    ".ssh",
    ".gnupg",
    ".aws",
    ".kube",
    ".ollama",
    "skills"
}

PERSONAL_EXTENSIONS = {
    ".md", ".markdown", ".txt",
    ".pdf", ".docx", ".odt", ".rtf",
    ".json", ".jsonl", ".html",
    ".csv", ".xml",
    ".yaml", ".yml", ".toml",
    ".py", ".rs", ".js", ".ts",
    ".sh", ".sql",
    ".db", ".sqlite", ".sqlite3",
}

LOG_CONTENT_EXTENSIONS = {
    ".md", ".markdown", ".txt", ".rtf",
    ".json", ".jsonl", ".html", ".csv", ".xml",
    ".yaml", ".yml", ".toml",
    ".py", ".rs", ".js", ".ts", ".sh", ".sql",
}

LOG_DIRS = {
    "log",
    "logs",
    "logging"
}

LOG_NAME_PATTERN = re.compile(
    r"(?:"
    r"\.log(?:\.|$)"
    r"|(?:^|[_-])log(?:[_.-]|$)"
    r")",
    re.IGNORECASE
)

TIMESTAMP_PATTERN = re.compile(
    r"(?:"
    r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
    r"|"
    r"\d{2}:\d{2}:\d{2}(?:\.\d+)?"
    r")"
)

LOG_LEVEL_PATTERN = re.compile(
    r"(?:"
    r"\[(?:TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL)\]"
    r"|"
    r"\b(?:TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL)\b"
    r")",
    re.IGNORECASE
)

STACK_TRACE_PATTERN = re.compile(
    r"(?:"
    r"^\s*(?:at|traceback|caused by)\b"
    r"|"
    r"\b(?:exception|error):"
    r")",
    re.IGNORECASE | re.MULTILINE
)


def is_cache_toolchain_directory(name):
    return name.lower() in {
        directory.lower()
        for directory in CACHE_TOOLCHAIN_DIRS
    }


def is_log_directory(name):
    return name.lower() in LOG_DIRS


def has_log_filename(name):
    return bool(LOG_NAME_PATTERN.search(name))


def has_personal_extension(filepath):
    return Path(filepath).suffix.lower() in PERSONAL_EXTENSIONS


def has_log_content(filepath):
    if Path(filepath).suffix.lower() not in LOG_CONTENT_EXTENSIONS:
        return False

    try:
        with open(filepath, "r", encoding="utf-8-sig") as file:
            sample = file.read(64 * 1024)

    except (UnicodeDecodeError, PermissionError, OSError):
        return False

    lines = [
        line.strip()
        for line in sample.splitlines()
        if line.strip()
    ]

    if not lines:
        return False

    timestamp_lines = sum(
        bool(TIMESTAMP_PATTERN.search(line))
        for line in lines
    )
    level_lines = sum(
        bool(LOG_LEVEL_PATTERN.search(line))
        for line in lines
    )
    stack_trace_lines = len(STACK_TRACE_PATTERN.findall(sample))

    return (
        timestamp_lines >= 3
        or level_lines >= 2
        or (
            timestamp_lines >= 1
            and level_lines >= 1
        )
        or stack_trace_lines >= 3
    )


def is_log_file(filepath):
    return (
        has_log_filename(os.path.basename(filepath))
        or has_log_content(filepath)
    )


def write_index_manifest(files):
    try:
        INDEX_MANIFEST_PATH.write_text(
            "\n".join(files) + ("\n" if files else ""),
            encoding="utf-8"
        )

    except OSError as error:
        raise RuntimeError(
            f"Could not write index manifest: {INDEX_MANIFEST_PATH}"
        ) from error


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
    log_files = 0
    unreadable_files = 0
    cache_directories = 0
    log_directories = 0
    unsupported_files = 0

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

                kept_dirs = []

                for directory in dirs:
                    directory_path = os.path.join(root, directory)

                    if os.path.islink(directory_path):
                        continue

                    if is_cache_toolchain_directory(directory):
                        cache_directories += 1
                        continue

                    if is_log_directory(directory):
                        log_directories += 1
                        continue

                    kept_dirs.append(directory)

                dirs[:] = kept_dirs

                for filename in files:

                    filepath = os.path.join(root, filename)

                    progress.update(1)

                    if os.path.islink(filepath):
                        continue

                    try:
                        if not os.path.isfile(filepath):
                            continue
                    except OSError:
                        continue

                    if not has_personal_extension(filepath):
                        unsupported_files += 1
                        continue

                    if is_log_file(filepath):
                        log_files += 1
                        continue

                    try:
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

        if not is_readable(filepath):
            unreadable_files += 1
            continue

        readable_files.append(filepath)
        readable_size += os.path.getsize(filepath)

    # Remove duplicate paths
    readable_files = sorted(set(readable_files))
    write_index_manifest(readable_files)

    # --------------------------------------
    # SCAN REPORT
    # --------------------------------------

    print("\n========== SCAN COMPLETE ==========")
    print(f"Files discovered:       {scanned}")
    print(f"Data files:             {len(readable_files)}")
    print(f"Log files skipped:      {log_files}")
    print(f"Unreadable files:       {unreadable_files}")
    print(f"Cache/toolchain dirs:   {cache_directories}")
    print(f"Log dirs skipped:       {log_directories}")
    print(f"Unsupported files:      {unsupported_files}")

    print("-----------------------------------")
    print(f"Total size scanned:     {format_size(total_size)}")
    print(f"Files to index size:    {format_size(readable_size)}")
    print(f"Index manifest:         {INDEX_MANIFEST_PATH}")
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