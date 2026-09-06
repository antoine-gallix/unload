import os
from pathlib import Path

import click

from unload.files import (
    choose_device,
    copy_multiple,
    day_timestamp,
    device_audio_files,
    media_devices,
)

DOWNLOAD_DIR = "~/Downloads/"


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
