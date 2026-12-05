"""On-demand download of large reference datasets from Hugging Face."""
import hashlib
import http.client
import os
import threading
import urllib.request
from pathlib import Path
from typing import NamedTuple

HF_URL = "https://huggingface.co/datasets/{repo}/resolve/{revision}/{path}"


class RemoteDataError(RuntimeError):
    """The dataset is not cached and cannot be downloaded."""


class RemoteFile(NamedTuple):
    repo: str
    revision: str  # full commit sha
    path: str
    sha256: str

    @property
    def url(self) -> str:
        return HF_URL.format(repo=self.repo, revision=self.revision, path=self.path)


TOPONYMS = RemoteFile(
    repo="TigreGotico/dicionario-de-toponimos-e-gentilicos",
    revision="98a760e5b745f0798480f04aa246398a395cdd8a",
    path="data/toponimos.jsonl",
    sha256="e7a0de4f8815d5084aa9fb8c65a6b32784bce00a5be7551933865c370d68c54f",
)

TOPONYM_ADDITIONS = RemoteFile(
    repo="TigreGotico/dicionario-de-toponimos-e-gentilicos",
    revision="98a760e5b745f0798480f04aa246398a395cdd8a",
    path="data/adicoes.jsonl",
    sha256="ec886236e0b1ec5d37ff51a921d227424b4793875a81f5c6a668d0ce75fa395c",
)

DEVERBAIS = RemoteFile(
    repo="TigreGotico/dicionario-de-nomes-deverbais",
    revision="95f67fb33fa55f68d8e251f4f7d35142ab616f91",
    path="data/deverbais.jsonl",
    sha256="16a3929090c582071f3e86a5e756f478229beec42f45ed464a2381ec11913411",
)


def cache_path(remote: RemoteFile) -> Path:
    root = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return root / "tugalex" / remote.repo / remote.revision / remote.path


def fetch(remote: RemoteFile) -> Path:
    """Path of the verified local copy; downloads it on first use."""
    target = cache_path(remote)
    if target.is_file() and _sha256(target.read_bytes()) == remote.sha256:
        return target
    if os.environ.get("TUGALEX_OFFLINE") == "1":
        raise RemoteDataError(
            f"TUGALEX_OFFLINE=1 and no valid copy of {remote.url} in the cache at {target}"
        )
    try:
        with urllib.request.urlopen(remote.url, timeout=60) as response:
            data = response.read()
        if _sha256(data) != remote.sha256:
            raise RemoteDataError(f"{remote.url} does not match the pinned sha256 {remote.sha256}")
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(f"{target.name}.{os.getpid()}.{threading.get_ident()}.part")
        partial.write_bytes(data)
        os.replace(partial, target)
    except (OSError, http.client.HTTPException) as error:
        raise RemoteDataError(
            f"cannot download {remote.url} to {target} ({error!r}); copy the file to "
            "that path or fix the network"
        ) from error
    return target


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
