from pathlib import Path


def get_files(path: str, extension: str = ".sql"):
    """Get a list of filenames in a given directory of the provided file type."""
    directory = Path(path)

    files = []
    for item in directory.glob(f"*{extension}"):
        if item.is_file():
            files.append(item.resolve())

    return files
