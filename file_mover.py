import os
import shutil
from pathlib import Path

SOURCE_DIR = Path(r"C:\Users\PC\Downloads")
DEST_DIR = Path(r"D:\Media\Other")
MIN_SIZE_BYTES = 1 * 1024 * 1024  # 1 MB (binary / 1,048,576 bytes)
EXCLUDED_EXTENSIONS = {".zip"}

# Set to True to preview moves without modifying any files
DRY_RUN = False


def get_unique_dest_path(dest_dir: Path, filename: str) -> Path:
    """Return a non-colliding path inside dest_dir by appending _1, _2, etc. if needed."""
    candidate = dest_dir / filename
    if not candidate.exists():
        return candidate

    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1
    while True:
        candidate = dest_dir / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def move_nested_files(
    source_dir: Path = SOURCE_DIR,
    dest_dir: Path = DEST_DIR,
    min_size_bytes: int = MIN_SIZE_BYTES,
    excluded_extensions: set[str] = EXCLUDED_EXTENSIONS,
    dry_run: bool = DRY_RUN,
) -> None:
    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {source_dir}")

    dest_dir.mkdir(parents=True, exist_ok=True)
    resolved_dest = dest_dir.resolve()

    moved_count = 0
    skipped_count = 0

    for root, dirs, files in os.walk(source_dir):
        root_path = Path(root)

        # Avoid walking into the destination folder if it ever sits inside source_dir
        dirs[:] = [d for d in dirs if (root_path / d).resolve() != resolved_dest]

        for filename in files:
            src_file = root_path / filename

            # Skip symlinks/reparse points to avoid unexpected loops or cross-volume issues
            if src_file.is_symlink():
                skipped_count += 1
                continue

            if src_file.suffix.lower() in excluded_extensions:
                skipped_count += 1
                continue

            try:
                file_size = src_file.stat().st_size
            except OSError as exc:
                print(f"[ERROR] Could not stat {src_file}: {exc}")
                skipped_count += 1
                continue

            if file_size <= min_size_bytes:
                skipped_count += 1
                continue

            dest_file = get_unique_dest_path(dest_dir, filename)

            if dry_run:
                print(f"[DRY RUN] {src_file} -> {dest_file} ({file_size / (1024 * 1024):.2f} MB)")
            else:
                try:
                    shutil.move(str(src_file), str(dest_file))
                    print(f"[MOVED] {src_file} -> {dest_file}")
                except OSError as exc:
                    print(f"[ERROR] Failed to move {src_file}: {exc}")
                    skipped_count += 1
                    continue

            moved_count += 1

    print(f"\nDone. Moved: {moved_count}, Skipped: {skipped_count}")


if __name__ == "__main__":
    move_nested_files()