# Simple-RAG

Simple-RAG scans configured directories, reads text files, generates embeddings
with Ollama, and stores them in a local ChromaDB database.

## Set up a new computer

Clone the repository:

```bash
git clone https://github.com/Jedimig08/Simple-RAG.git
cd Simple-RAG
```

Run the setup script:

```bash
bash setup.sh
```

The setup script:

- Installs `uv` if it is not already available.
- Uses `uv` to install Python 3.11.
- Creates `.venv`.
- Installs dependencies from `pyproject.toml`.
- Creates `uv.lock`.
- Creates `config.toml` from `config.example.toml` if it does not already exist.

The setup script does not install Ollama.

## Configure which directories to scan

`setup.sh` creates a local `config.toml` from `config.example.toml`. Edit
`config.toml` to choose the directories to scan:

```toml
scan_dirs = [
    "~/Documents",
    "~/Desktop",
    "~/Downloads"
]
```

`config.toml` is local and ignored by Git. Existing configuration is not
overwritten when `setup.sh` runs again.

The scan skips hidden directories (unless named in `ALLOWED_HIDDEN_DIRS`),
common cache and toolchain directories, this project's own directory, log
directories, log files, generated/legal filenames such as `LICENSE.txt`,
`strings.xml`, and `CMakeLists.txt`, and files smaller than `MIN_FILE_BYTES`.
Files with ambiguous names are sampled for log-like timestamps, levels, and
stack traces. Keep `scan_dirs` limited to directories that should be indexed.
The scan reports the selected files' total size along with skip counters.

## Install and start Ollama

Install Ollama:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Start the Ollama server:

```bash
ollama serve
```

In another terminal, download the embedding model used by the project:

```bash
ollama pull hf.co/CompendiumLabs/bge-base-en-v1.5-gguf
```

Ollama must be running before `main.py` is started.

## Run the project

From the repository directory:

```bash
uv run python main.py
```

`uv` is not required for every run. The environment can be run directly:

```bash
.venv/bin/python main.py
```

Or activate it for the current terminal:

```bash
source .venv/bin/activate
python main.py
```

## Export the dataset to a USB drive

`export_to_usb.py` runs the same discovery filters and copies the selected files
to a mounted USB drive. It does not create embeddings or touch ChromaDB.

```bash
.venv/bin/python export_to_usb.py
```

The mounted USB drive is detected automatically. When more than one is mounted,
choose one explicitly:

```bash
.venv/bin/python export_to_usb.py --usb /run/media/mnadais/USB
```

Files are copied into `rag-dataset/` on the drive, keeping their paths relative
to the home directory. Files already present with the same size and modified
time are skipped. Use `--dry-run` to see what would be copied without writing.

## Update the environment

After changing `pyproject.toml`, run:

```bash
bash setup.sh
```

This synchronizes `.venv` with the project dependencies. Commit `uv.lock` to
preserve exact dependency versions.

## Local files

The following files and directories are local or generated and are not cloned:

- `.venv/`: Python virtual environment
- `config.toml`: local scan configuration
- `chroma_db/`: local ChromaDB database
- `data/`: copied local data

The application creates `chroma_db/` when it runs.
