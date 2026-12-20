import os

dataset = []

def dataset():
    folders = [
        os.path.expanduser("~/Documents"),
        os.path.expanduser("~/Desktop"),
        os.path.expanduser("~/Downloads")
    ]

    for folder in folders:

        if not os.path.isdir(folder):
            continue

        for root, dirs, files in os.walk(folder):

            for filename in files:

                filepath = os.path.join(root, filename)

                try:
                    with open(filepath, "r", encoding="utf-8") as file:
                        content = file.read()

                        if content.strip():
                            dataset.append({
                                "filename": filename,
                                "path": filepath,
                                "content": content
                            })

                except (UnicodeDecodeError, PermissionError, OSError):
                    continue

    print(f"Loaded {len(dataset)} text files")
    return dataset