"""Persistent content-hash cache for Folder Obsidianizer scans."""

from __future__ import annotations

import builtins
from pathlib import Path

from obsidianizer.obsidianize import (
    HashCache,
    ObsidianizeConfig,
    _compute_content_hashes,
    scan_tree,
    update_cards,
    use_hash_cache,
)
from obsidianizer.ui import UIApp


def _make_project(root: Path) -> Path:
    d = root / "docs"
    d.mkdir(parents=True)
    (d / "f.txt").write_text("hello", encoding="utf-8")
    return d


def _folder(root: Path):
    return scan_tree(root, ObsidianizeConfig())["docs"]


def test_hash_cache_skips_unchanged_file_reads(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "proj"
    _make_project(root)
    cache_path = tmp_path / "scan-hash-index.json"
    reads: list[str] = []
    real_open = builtins.open

    def spy(file, *args, **kwargs):
        if str(file).endswith("f.txt"):
            reads.append(str(file))
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", spy)

    cache = HashCache.load(cache_path)
    with use_hash_cache(cache):
        h1 = _compute_content_hashes(_folder(root))
    cache.save()
    assert len(reads) == 1

    # second pass with the loaded index: the unchanged file is not read again
    cache2 = HashCache.load(cache_path)
    with use_hash_cache(cache2):
        h2 = _compute_content_hashes(_folder(root))
    assert h2 == h1
    assert len(reads) == 1


def test_hash_cache_detects_changed_file(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    docs = _make_project(root)
    cache = HashCache(tmp_path / "scan-hash-index.json")
    with use_hash_cache(cache):
        h1 = _compute_content_hashes(_folder(root))
    (docs / "f.txt").write_text("hello changed", encoding="utf-8")
    with use_hash_cache(cache):
        h2 = _compute_content_hashes(_folder(root))
    assert h1["docs/f.txt"] != h2["docs/f.txt"]


def test_hash_cache_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "cache" / "scan-hash-index.json"
    cache = HashCache(target)
    p = tmp_path / "a.bin"
    p.write_bytes(b"abc")
    st = p.stat()
    cache.put(p, st.st_size, st.st_mtime_ns, "deadbeef1234")
    assert cache.dirty
    assert cache.save() is True
    assert target.exists()

    loaded = HashCache.load(target)
    assert loaded.get(p, st.st_size, st.st_mtime_ns) == "deadbeef1234"
    assert loaded.get(p, st.st_size + 1, st.st_mtime_ns) is None
    assert loaded.get(p, st.st_size, st.st_mtime_ns + 1) is None


def test_hash_cache_ignores_corrupt_index(tmp_path: Path) -> None:
    target = tmp_path / "scan-hash-index.json"
    target.write_text("{not json", encoding="utf-8")
    cache = HashCache.load(target)
    assert cache.entries == {}


def test_obs_scan_persists_index_and_avoids_rereads(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "proj"
    _make_project(root)
    update_cards(root, ObsidianizeConfig())  # cards exist -> hashes are computed
    app = UIApp()
    app.settings.config_path = tmp_path / "config.yml"

    reads: list[str] = []
    real_open = builtins.open

    def spy(file, *args, **kwargs):
        if str(file).endswith("f.txt"):
            reads.append(str(file))
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", spy)

    r1 = app.obs_scan(str(root))
    assert r1["ok"] is True
    assert (tmp_path / "scan-hash-index.json").is_file()
    first = len(reads)
    assert first >= 1

    r2 = app.obs_scan(str(root))
    assert r2["ok"] is True
    assert len(reads) == first  # cached hash: project file not re-read


def test_update_cards_accepts_hash_cache(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    _make_project(root)
    cache = HashCache(tmp_path / "scan-hash-index.json")
    summary = update_cards(root, ObsidianizeConfig(), hash_cache=cache)
    assert summary.created >= 1
    assert cache.entries  # hashes recorded during the run
