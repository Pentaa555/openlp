"""
The :mod:`~openlp.core.lib.videoframes` module provides utilities for extracting
preview frames from video files for use as background thumbnails.
"""
import hashlib
import logging
import subprocess
from pathlib import Path

from openlp.core.common.applocation import AppLocation

log = logging.getLogger(__name__)


def _cache_dir() -> Path:
    return AppLocation.get_section_data_path('video_frame_cache')


def _cache_path_for(video_path: Path) -> Path:
    key = hashlib.md5(str(video_path).encode()).hexdigest()
    return _cache_dir() / f'{key}.png'


def get_video_preview_frame(theme) -> 'Path | None':
    """
    Return a Path to a cached PNG frame for the video background in *theme*.
    Returns None if the video file is missing or ffmpeg extraction fails.
    """
    if not theme.background_filename:
        return None
    video_path = Path(str(theme.background_filename))
    if not video_path.is_file():
        return None
    cache_path = _cache_path_for(video_path)
    if cache_path.exists():
        return cache_path
    return _extract_frame(video_path, cache_path)


def cache_video_preview_frame(theme) -> None:
    """Pre-cache a preview frame for the video background in *theme*."""
    get_video_preview_frame(theme)


def _extract_frame(video_path: Path, cache_path: Path) -> 'Path | None':
    try:
        result = subprocess.run(
            ['ffmpeg', '-y', '-ss', '0', '-i', str(video_path),
             '-vframes', '1', '-q:v', '2', str(cache_path)],
            capture_output=True,
            timeout=10,
        )
        if result.returncode == 0 and cache_path.exists():
            return cache_path
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass
    log.warning('Failed to extract preview frame from %s', video_path)
    return None
