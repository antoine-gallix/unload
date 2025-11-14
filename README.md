# Unload

`unload` is a command line tool to simplify downloading audio files from a mounted device.

# Commands

## List mounted devices

`unload devices`

List devices in the `/run/media` directory

## List files in the device

`unload files`

List audio files in the chosen devices. Hidden directories and files, those starting with a dot, are ignored. Audio files are selected by their extension, `.wav` and `.mp3`.

Device choosing is not yet implemented. Currently only work if there is only one devices.

## Download files

`unload download`

If the files found with `unload files` look good, `unload download` will download them in `~/Documents/YYYY-MM-DD_DEVICENAME`. With colorful progressbars please.

