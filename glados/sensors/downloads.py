import os
from typing import Callable, Optional

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from watchdog.observers.api import BaseObserver

from glados.config import Config
from glados.models import Event, file_event

PARTIAL_SUFFIXES = (".crdownload", ".part", ".tmp")


def is_partial_download(name: str) -> bool:
    """Pure."""
    return name.endswith(PARTIAL_SUFFIXES)


def make_download_handler(emit: Callable[[Event], None]) -> FileSystemEventHandler:
    handler = FileSystemEventHandler()

    def announce(path: str) -> None:
        name = os.path.basename(path)
        if not is_partial_download(name):
            emit(file_event(name))

    def on_created(event):
        if not event.is_directory:
            announce(event.src_path)

    def on_moved(event):
        # Browsers rename "file.pdf.crdownload" to "file.pdf" when the download finishes.
        if not event.is_directory:
            announce(event.dest_path)

    handler.on_created = on_created
    handler.on_moved = on_moved
    return handler


def start_downloads_observer(cfg: Config,
                             emit: Callable[[Event], None]) -> Optional[BaseObserver]:
    if not os.path.isdir(cfg.downloads_dir):
        return None
    observer = Observer()
    observer.schedule(make_download_handler(emit), cfg.downloads_dir, recursive=False)
    observer.start()
    return observer