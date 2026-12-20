
import os
import shlex
import subprocess
from pathlib import Path

from dataset import discover_files


HOME_DIR = Path.home().resolve()


def send_files(server, remote_directory):

    # 1. Discover readable files
    files = discover_files()

    selected_files = []
    total_size = 0

    # Exclude common credential files
    private_names = {
        ".env", ".netrc", ".npmrc",
        "credentials", "credentials.json",
        "id_rsa", "id_ed25519"
    }

    private_extensions = {
        ".pem", ".key", ".p12", ".pfx"
    }

    for filepath in files:

        path = Path(filepath)

        try:
            relative_path = path.resolve().relative_to(HOME_DIR)
        except ValueError:
            continue

        if (
            path.name.lower() in private_names
            or path.name.lower().startswith(".env.")
            or path.suffix.lower() in private_extensions
        ):
            continue

        try:
            file_size = path.stat().st_size
        except OSError:
            continue

        selected_files.append(relative_path.as_posix())
        total_size += file_size

    # 2. Display transfer information
    print("\n========== TRANSFER ==========")
    print(f"Files:       {len(selected_files):,}")
    print(f"Total size:  {total_size / (1024**3):.2f} GB")
    print(f"Server:      {server}")
    print(f"Destination: {remote_directory}")
    print("==============================\n")

    if not selected_files:
        print("No files to transfer.")
        return

    confirm = input("Start copying? (yes/no): ")

    if confirm.lower() != "yes":
        print("Transfer cancelled.")
        return

    # 3. Prepare the server directory
    remote = shlex.quote(remote_directory)

    subprocess.run(
        [
            "ssh",
            server,
            f"mkdir -p -- {remote}"
        ],
        check=True
    )

    # 4. Prepare file manifest
    manifest = b"\0".join(
        os.fsencode("./" + path)
        for path in selected_files
    ) + b"\0"

    # 5. Create tar stream locally
    tar_command = [
        "tar",
        "-c",
        "-f",
        "-",
        "-C",
        str(HOME_DIR),
        "--null",
        "-T",
        "-"
    ]

    # 6. Extract directly on the server
    ssh_command = [
        "ssh",
        server,
        f"tar -C {remote} -xf -"
    ]

    print("\nCopying files to server...\n")

    tar_process = subprocess.Popen(
        tar_command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE
    )

    ssh_process = subprocess.Popen(
        ssh_command,
        stdin=tar_process.stdout
    )

    tar_process.stdout.close()

    tar_process.communicate(input=manifest)

    ssh_status = ssh_process.wait()

    if tar_process.returncode != 0 or ssh_status != 0:
        raise RuntimeError("File transfer failed.")

    print("\nTransfer completed successfully!")
    print(f"Files copied: {len(selected_files):,}")
    print(f"Data copied: {total_size / (1024**3):.2f} GB")


if __name__ == "__main__":

    server = input("Server (user@IP): ").strip()

    remote_directory = input(
        "Remote directory (absolute path): "
    ).strip()

    send_files(server, remote_directory)
