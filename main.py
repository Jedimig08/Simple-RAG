from tqdm import tqdm

from dataset import discover_files, load_file
from indexer import index_file
from database import collection


def main():

    # ======================================
    # PHASE 1: DISCOVER FILES
    # ======================================

    files = discover_files()

    if not files:
        print("No readable files found.")
        return

    # ======================================
    # PHASE 2: INDEX FILES
    # ======================================

    print("\nStarting indexing...\n")

    indexed = 0
    unchanged = 0
    skipped = 0
    failed = 0
    total_chunks = 0

    for filepath in tqdm(
        files,
        desc="Indexing files",
        unit="file"
    ):

        # Read one file
        file_data = load_file(filepath)

        if file_data is None:
            skipped += 1
            continue

        try:

            # Send file to indexer
            status, chunk_count = index_file(file_data)

            if status == "indexed":
                indexed += 1
                total_chunks += chunk_count

            elif status == "unchanged":
                unchanged += 1

            else:
                skipped += 1

        except Exception as error:

            failed += 1

            tqdm.write(
                f"Failed: {filepath} - {error}"
            )

    # ======================================
    # PHASE 3: FINAL REPORT
    # ======================================

    print("\n========== INDEXING COMPLETE ==========")

    print(f"New/updated files: {indexed}")
    print(f"Unchanged files:   {unchanged}")
    print(f"Skipped files:     {skipped}")
    print(f"Failed files:      {failed}")

    print("---------------------------------------")

    print(f"New chunks:        {total_chunks}")
    print(f"Total DB chunks:   {collection.count()}")

    print("=======================================\n")


if __name__ == "__main__":
    main()
