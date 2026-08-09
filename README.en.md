# Codex Image Gallery

A local-first web gallery for Codex and AI-generated images. It scans folders you choose and turns scattered image files into a searchable library with categories, prompt metadata, favorites, custom tags, full-image preview, and a recoverable trash workflow.

[中文说明](README.md)

## Highlights

- Add, edit, remove, and select a default scan path
- Scan PNG, JPEG, WebP, GIF, AVIF, BMP, HEIC/HEIF, ICO, SVG, and TIFF images
- Follow directory symlinks safely and surface permission or file-read warnings in scan path settings
- Browse an expandable folder tree for every scan root and filter a folder with all descendants
- Search filenames, paths, categories, tags, and generation prompts
- Filter by locally inferred time, role, scene, prop, style, type, tone, orientation, resolution, project, source, and format
- Browse with combined facets or a month-by-month timeline
- Read prompt metadata from adjacent JSON sidecar files
- Favorite images and edit per-image tags
- Select visible images to copy into a chosen folder, package as ZIP, add tags, or move to the recoverable trash in batches
- Configure a character library and copy one or many images into an existing or newly created character folder
- Search, rename, and delete tags from a central tag manager
- Fit portrait, landscape, ultra-wide, and ultra-tall images in the preview
- Generate local WebP thumbnails and load large libraries incrementally
- Clean exact-hash duplicates while prioritizing favorites, prompts, and custom tags; removed copies remain recoverable
- Detect and clean Codex video frames into the recoverable trash together with prompt sidecars
- Light, dark, and system themes
- Listen on `127.0.0.1` by default and never upload images
- Launch scripts for macOS, Linux, and Windows

## Quick start

Python 3.10 or newer is required. Pillow is recommended for thumbnail generation; the app can still run without it.

Clone or download the repository, then run these commands from the project root:

```bash
python3 -m pip install -r requirements.txt
python3 server.py --open
```

You can also use `start.command` on macOS, `start.sh` on Linux, or `start.bat` on Windows. The default URL is [http://127.0.0.1:4177](http://127.0.0.1:4177).

On a fresh install, `~/Pictures` is provided as the default scan path. You can change it, add more paths, or remove paths from the settings dialog.

## Character library

Open **Character library settings** in the sidebar and select an existing folder as the library root. Each direct child folder represents one character.

Use **Set as character** in an image preview, or select multiple images and choose **Add to character library**. You can choose an existing character or enter a new name. Missing character folders are created automatically. Images and available prompt JSON sidecars are copied without overwriting existing files; duplicate filenames receive a numeric suffix.

## Local data and privacy

Configuration, favorites, tags, thumbnails, and the gallery trash are stored in `~/.codex-image-gallery` by default. Images are never copied into the repository or sent to a third-party service.

For backward compatibility, an existing `.codex-image-library` directory next to an older installation is reused automatically.

Deleting an image first moves it and its prompt sidecar into the gallery trash. A file is removed permanently only after using “Delete permanently” or “Empty trash.”

## Configuration

```bash
CODEX_IMAGE_ROOT="$HOME/Pictures/AI" \
CODEX_IMAGE_STATE_DIR="$HOME/.codex-image-gallery" \
python3 server.py --open
```

Run `python3 server.py --help` for all command-line options. Network access is disabled by default; a non-loopback host requires the explicit `--allow-network` option and should only be used on trusted networks.

## Development

The project has no frontend build step. The backend uses the Python standard library, while the UI uses vanilla HTML, CSS, and JavaScript.

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile server.py
node --check static/app.js
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) before contributing.

## License

[MIT](LICENSE)
