import os
from pathlib import Path

import arrow
from funcy import all_fn, complement
from humanize import naturalsize
from loguru import logger
from rich.progress import Progress

MEDIA_DIRECTORY = "/run/media"
AUDIO_SUFFIXES = [".wav", ".mp3"]
CHUNK_SIZE = 4 * 2**10


def media_devices():
    """Return list of paths to mounted media"""
    user_media_dir = Path(MEDIA_DIRECTORY) / os.getlogin()
    return [Path(device) for device in user_media_dir.iterdir()]


def choose_device():
    devices = media_devices()
    if len(devices) == 1:
        logger.info("only one mounted media device")
        return devices[0]
    else:
        raise RuntimeError


def walk_files(directory: Path):
    """Yield files recursively from a directory"""
    for path, _, files in directory.walk():
        for file in files:
            yield path / file


def is_name_hidden(path: Path):
    """Name of file or dir has hidden pattern"""
    return str(path.name).startswith(".")


def is_hidden(path: Path):
    """File or dir is hidden, or has a hidden parent dir"""
    return is_name_hidden(path) or any(map(is_name_hidden, path.parents))


def is_file_audio(path: Path):
    """Fine name matches audio suffixes"""
    if not path.is_file():
        raise TypeError
    return path.suffix in AUDIO_SUFFIXES


def device_audio_files(device):
    """Search for audio files from a path

    Ignore hidden files and dirs
    """
    logger.info(f"searching {device}")
    logger.info("ignoring hidden directories")
    logger.info(f"filtering files with extensions {AUDIO_SUFFIXES}")
    all_files = list(walk_files(device))
    logger.debug(f"found {len(all_files)} files")
    audio_files = list(
        filter(all_fn(complement(is_hidden), is_file_audio), walk_files(device))
    )
    logger.debug(f"found {len(all_files)} audio files")
    return audio_files


def day_timestamp():
    return arrow.now().format("YYYY-MM-DD")


def style_dir(path):
    return f"<green>{path}</green>"


def style_file(path):
    return f"<blue>{path}</blue>"


def style_path(path):
    if path.is_file():
        return style_file(path)
    elif path.is_dir():
        return style_dir(path)
    else:
        return str(path)


def ensure_dir_exists(dir_path: Path):
    logger.opt(colors=True).info(f"ensure destination exists: {style_path(dir_path)}")
    dir_path.mkdir(parents=True, exist_ok=True)


def copy_one(src_file, dest_dir):
    file_size = src_file.stat().st_size
    logger.opt(colors=True).info(
        f"copy {naturalsize(file_size)}: {style_file(src_file)} -> {style_dir(dest_dir)}"
    )
    ensure_dir_exists(dest_dir)
    with (
        src_file.open("rb") as src_file_b,
        (dest_dir / src_file.name).open("wb") as dst_file_b,
    ):
        with Progress() as progress:
            task = progress.add_task(src_file.name, total=file_size)
            while chunk := src_file_b.read(CHUNK_SIZE):
                dst_file_b.write(chunk)
                progress.advance(task, len(chunk))


def copy_multiple(src_files, dest_dir):
    file_sizes = {src_file: src_file.stat().st_size for src_file in src_files}
    total_file_sizes = sum(file_sizes.values())
    logger.opt(colors=True).info(
        f"copy {len(file_sizes)} files to {style_dir(dest_dir)} "
        f"({naturalsize(total_file_sizes)})"
    )
    ensure_dir_exists(dest_dir)
    with Progress() as progress:
        global_task = progress.add_task(
            f"{len(file_sizes)} files to {dest_dir}", total=total_file_sizes
        )
        for src_file in src_files:
            with (
                src_file.open("rb") as src_file_b,
                (dest_dir / src_file.name).open("wb") as dst_file_b,
            ):
                file_task = progress.add_task(src_file.name, total=file_sizes[src_file])
                while chunk := src_file_b.read(CHUNK_SIZE):
                    current_chunk_size = len(chunk)
                    dst_file_b.write(chunk)
                    progress.advance(global_task, current_chunk_size)
                    progress.advance(file_task, current_chunk_size)
