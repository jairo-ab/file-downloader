from __future__ import annotations

from dataclasses import dataclass
import shutil
from typing import Callable

import yt_dlp


@dataclass
class DownloadOptions:
    url: str
    output_dir: str
    extract_audio: bool = False
    download_playlist: bool = False


@dataclass
class MediaInfo:
    url: str
    title: str
    uploader: str
    duration_seconds: int | None
    is_playlist: bool
    entries_count: int
    webpage_url: str


@dataclass
class PlaylistItem:
    title: str
    url: str
    duration_seconds: int | None


class YtDlpDownloader:
    def __init__(self, progress_hook: Callable[[str], None] | None = None) -> None:
        self._progress_hook = progress_hook

    @staticmethod
    def has_ffmpeg() -> bool:
        return shutil.which("ffmpeg") is not None

    @staticmethod
    def has_js_runtime() -> bool:
        return shutil.which("node") is not None or shutil.which("deno") is not None

    def get_media_info(self, url: str, download_playlist: bool = False) -> MediaInfo:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": not download_playlist,
            "socket_timeout": 15,
            "extractor_retries": 0,
            "retries": 0,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        if not info:
            raise ValueError("Nao foi possivel obter informacoes da URL.")

        entries = info.get("entries") or []
        is_playlist = bool(entries)
        first_entry = entries[0] if is_playlist and entries else info
        if not first_entry:
            raise ValueError("A URL nao retornou midia disponivel para download.")

        return MediaInfo(
            url=url,
            title=(info.get("title") or first_entry.get("title") or "Sem titulo").strip(),
            uploader=(info.get("uploader") or first_entry.get("uploader") or "Desconhecido").strip(),
            duration_seconds=first_entry.get("duration"),
            is_playlist=is_playlist,
            entries_count=len(entries),
            webpage_url=info.get("webpage_url") or first_entry.get("webpage_url") or url,
        )

    def get_playlist_items(self, url: str, max_items: int = 200) -> list[PlaylistItem]:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": False,
            "extract_flat": True,
            "playlistend": max_items,
            "socket_timeout": 20,
            "extractor_retries": 0,
            "retries": 0,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        entries = (info or {}).get("entries") or []
        items: list[PlaylistItem] = []
        for entry in entries:
            if not entry:
                continue
            entry_url = entry.get("url") or entry.get("webpage_url")
            if not entry_url:
                continue
            resolved_url = entry_url
            if "://" not in resolved_url:
                resolved_url = f"https://www.youtube.com/watch?v={resolved_url}"
            items.append(
                PlaylistItem(
                    title=(entry.get("title") or "Sem titulo").strip(),
                    url=resolved_url,
                    duration_seconds=entry.get("duration"),
                )
            )
        return items

    def download(self, options: DownloadOptions) -> None:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "outtmpl": f"{options.output_dir}/%(title)s.%(ext)s",
            "noplaylist": not options.download_playlist,
            "progress_hooks": [self._handle_progress],
            "socket_timeout": 30,
        }

        if options.extract_audio:
            ydl_opts["format"] = "bestaudio/best"
            if self.has_ffmpeg():
                ydl_opts["postprocessors"] = [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([options.url])

    def _handle_progress(self, data: dict) -> None:
        if not self._progress_hook:
            return

        status = data.get("status", "")
        if status == "downloading":
            percent = data.get("_percent_str", "").strip()
            speed = data.get("_speed_str", "").strip()
            eta = data.get("_eta_str", "").strip()
            self._progress_hook(f"Baixando: {percent} | Velocidade: {speed} | ETA: {eta}")
        elif status == "finished":
            self._progress_hook("Download concluido. Processando arquivo...")
