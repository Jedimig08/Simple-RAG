import tempfile
from pathlib import Path

from dataset import discover_files
from indexer import index_files


def create_index_report(files):
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        prefix="simple-rag-index-",
        suffix=".txt",
        delete=False,
    ) as report:
        report.write(f"Files selected for indexing: {len(files)}\n")
        for filepath in files:
            report.write(f"{filepath}\n")

        return Path(report.name)


def remove_index_report(report_path):
    try:
        report_path.unlink(missing_ok=True)
    except OSError as error:
        print(f"Could not remove temporary report {report_path}: {error}")


def main():

    # PHASE 1: Discover readable files
    files = discover_files()

    if not files:
        print("No readable files found.")
        return

    report_path = create_index_report(files)

    # PHASE 2: Send files to the indexer
    try:
        print(f"Temporary index report: {report_path}")
        index_files(files)
    finally:
        remove_index_report(report_path)


if __name__ == "__main__":
    main()
    