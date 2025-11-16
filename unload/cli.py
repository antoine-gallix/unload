import os
from pathlib import Path

import arrow
import click
from funcy import all_fn, complement
from humanize import naturalsize
from rich import print
from rich.progress import Progress
from rich.text import Text

AUDIO_SUFFIXES = [".wav", ".mp3"]
MEDIA_DIRECTORY = "/run/media"
DOWNLOAD_DIR = "~/Downloads/"
CHUNK_SIZE = 4 * 2**10


def media_devices():
    """Return list of paths to mounted media"""
    user_media_dir = Path(MEDIA_DIRECTORY) / os.getlogin()
    return [Path(device) for device in user_media_dir.iterdir()]


def choose_device():
    devices = media_devices()
    if len(devices) == 1:
        print("only one mounted media device")
        return devices[0]
    else:
        raise RuntimeError


def walk_files(path: Path):
    for path, _, files in path.walk():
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
    print(f"searching {device}")
    print("ignoring hidden directories")
    print(f"filtering files with extensions {AUDIO_SUFFIXES}")
    return list(
        filter(all_fn(complement(is_hidden), is_file_audio), walk_files(device))
    )


def day_timestamp():
    return arrow.now().format("YYYY-MM-DD")


def style_dir(path):
    return Text(str(path), style="green")


def style_file(path):
    return Text(str(path), style="blue")


def style_path(path):
    if path.is_file():
        return style_file(path)
    elif path.is_dir():
        return style_dir(path)
    else:
        return Text(str(path))


def ensure_dir_exists(dir_path: Path):
    print(f"ensure destination exists: {style_path(dir_path)}")
    dir_path.mkdir(parents=True, exist_ok=True)


def copy_one(src_file, dest_dir):
    file_size = src_file.stat().st_size
    print(
        Text.assemble(
            "copy ",
            naturalsize(file_size),
            ": ",
            style_file(src_file),
            " -> ",
            style_dir(dest_dir),
        )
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
    print(
        Text.assemble(
            "copy ",
            str(len(file_sizes)),
            " files to ",
            style_dir(dest_dir),
            " (",
            naturalsize(total_file_sizes),
            ")",
        )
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


# --------------------------------
main = click.Group()


@main.command
def devices():
    """List mounted media devices"""
    for i, device in enumerate(media_devices()):
        print(f"- {i}: {device.name}")


@main.command
def files():
    """List files"""
    device = choose_device()
    for file in device_audio_files(device):
        print(file.relative_to(device))


@main.command
def download():
    """Download files"""
    device = choose_device()
    files = device_audio_files(device)
    destination_dir = (
        Path(DOWNLOAD_DIR).expanduser().resolve() / f"{day_timestamp()}_{device.name}"
    )
    copy_multiple(files, destination_dir)


@main.command
def delete():
    """Delete audio files"""
    device = choose_device()
    files = device_audio_files(device)
    for file in files:
        print(file)
    if click.confirm(f"delete {len(files)} files?"):
        for file in files:
            os.remove(file)
            print(f"deleted {file}")
