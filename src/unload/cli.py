import os
import sys
from pathlib import Path

import click
from loguru import logger

from unload.files import (
    choose_device,
    copy_multiple,
    day_timestamp,
    device_audio_files,
    media_devices,
)

DOWNLOAD_DIR = "~/Downloads/"


@click.group()
@click.option("--debug", is_flag=True, help="Set logging level to debug")
def main(debug):
    logger.remove()
    logger.add(
        sys.stderr,
        format="<level>{message}</level>",
        level="DEBUG" if debug else "INFO",
    )


@main.command
def devices():
    """List mounted media devices"""
    for i, device in enumerate(media_devices()):
        logger.info(f"- {i}: {device.name}")


@main.command
def files():
    """List files"""
    device = choose_device()
    for file in device_audio_files(device):
        logger.info(f"{file.relative_to(device)}")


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
        logger.info(f"{file}")
    if click.confirm(f"delete {len(files)} files?"):
        for file in files:
            os.remove(file)
            logger.info(f"deleted {file}")
