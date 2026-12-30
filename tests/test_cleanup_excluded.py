"""Cleanup of Obsidianizer-created notes in unchecked/excluded folders."""

from __future__ import annotations

from pathlib import Path

from obsidianizer.obsidianize import (
    ObsidianizeConfig,
    cleanup_excluded_artifacts,
    update_cards,
)
from obsidianizer.ui import UIApp


def _mk(root: Path, rel: str) -> Path:
    d = root / Path(*rel.split("/")) if rel else root
    d.mkdir(parents=True, exist_ok=True)
    (d / "f.txt").write_text("x", encoding="utf-8")
    return d


def _ui_app(tmp_path: Path) -> UIApp:
    app = UIApp()
    app.settings.config_path = tmp_path / "config.yml"
    return app


def test_cleanup_removes_owned_card_notes_and_review(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    _mk(tmp_path, "src")
    update_cards(tmp_path, ObsidianizeConfig())
    docs = tmp_path / "docs"
    (docs / "docs_обзор.md").write_text(
        "---\ntype: обзор\ngenerated: 2026-01-01 10:00\nmodel: m\n---\n\nОбзор\n",
        encoding="utf-8",
    )
    foreign_project = docs / "f.txt"

    summary = cleanup_excluded_artifacts(tmp_path, ["docs"])

    assert not (docs / "docs.md").exists()
    assert not (docs / "docs_заметки.md").exists()
    assert not (docs / "docs_обзор.md").exists()
    assert foreign_project.read_text(encoding="utf-8") == "x"
    assert docs.is_dir()  # project folder itself is never removed
    assert set(summary.removed) == {
        "docs/docs.md",
        "docs/docs_заметки.md",
        "docs/docs_обзор.md",
    }
    # selected sibling untouched
    assert (tmp_path / "src" / "src.md").exists()
    assert (tmp_path / "src" / "src_заметки.md").exists()
    assert not summary.skipped and not summary.failed


def test_cleanup_skips_foreign_and_orphan_notes(tmp_path: Path) -> None:
    docs = _mk(tmp_path, "docs")
    # foreign card (no marker) + notes with the same naming scheme
    (docs / "docs.md").write_text("# Моя заметка\n", encoding="utf-8")
    (docs / "docs_заметки.md").write_text("мой текст\n", encoding="utf-8")
    (docs / "docs_обзор.md").write_text("чужой обзор\n", encoding="utf-8")

    summary = cleanup_excluded_artifacts(tmp_path, ["docs"])

    assert (docs / "docs.md").exists()
    assert (docs / "docs_заметки.md").exists()
    assert (docs / "docs_обзор.md").exists()
    assert summary.removed == []
    assert set(summary.skipped) == {
        "docs/docs.md",
        "docs/docs_заметки.md",
        "docs/docs_обзор.md",
    }


def test_cleanup_removes_orphan_notes_when_card_already_deleted(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    update_cards(tmp_path, ObsidianizeConfig())
    docs = tmp_path / "docs"
    # simulate a card deleted earlier: the Obsidianizer notes file remains
    (docs / "docs.md").unlink()
    assert (docs / "docs_заметки.md").exists()

    dry = cleanup_excluded_artifacts(tmp_path, ["docs"], dry_run=True)
    assert dry.removed == ["docs/docs_заметки.md"]
    assert (docs / "docs_заметки.md").exists()

    res = cleanup_excluded_artifacts(tmp_path, ["docs"])
    assert res.removed == ["docs/docs_заметки.md"]
    assert not (docs / "docs_заметки.md").exists()


def test_cleanup_does_not_delete_foreign_orphan_notes(tmp_path: Path) -> None:
    docs = _mk(tmp_path, "docs")
    (docs / "docs_заметки.md").write_text("мой текст\n", encoding="utf-8")
    summary = cleanup_excluded_artifacts(tmp_path, ["docs"])
    assert (docs / "docs_заметки.md").exists()
    assert summary.removed == []
    assert summary.skipped == ["docs/docs_заметки.md"]


def test_obs_scan_counts_orphan_notes_for_cleanup(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    update_cards(tmp_path, ObsidianizeConfig())
    docs = tmp_path / "docs"
    (docs / "docs.md").unlink()
    app = _ui_app(tmp_path)
    r = app.obs_scan(str(tmp_path))
    by_rel = {f["rel"]: f for f in r["folders"]}
    assert by_rel["docs"]["card"] == "missing"
    assert by_rel["docs"]["notes_count"] == 1  # orphan notes still offered


def test_cleanup_protects_checked_rels_and_ancestors(tmp_path: Path) -> None:
    _mk(tmp_path, "src/features/auth")
    _mk(tmp_path, "src/other")
    update_cards(tmp_path, ObsidianizeConfig())

    # Parent unchecked, child checked: the child and the ancestor chain
    # (root, src, features) stay as structural containers.
    summary = cleanup_excluded_artifacts(
        tmp_path, ["src", "src/other"], protect=["src/features/auth"]
    )

    auth = tmp_path / "src" / "features" / "auth"
    assert (auth / "auth.md").exists()
    assert (auth / "auth_заметки.md").exists()
    assert (tmp_path / "src" / "src.md").exists()
    assert (tmp_path / "src" / "features" / "features.md").exists()
    # the unchecked sibling is cleaned
    assert not (tmp_path / "src" / "other" / "other.md").exists()
    assert not (tmp_path / "src" / "other" / "other_заметки.md").exists()
    assert not summary.removed == []


def test_cleanup_root_skipped_when_any_child_checked(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    update_cards(tmp_path, ObsidianizeConfig())
    root_card = tmp_path / (tmp_path.name + ".md")
    root_notes = tmp_path / (tmp_path.name + "_заметки.md")
    assert root_card.exists() and root_notes.exists()

    cleanup_excluded_artifacts(tmp_path, [""], protect=["docs"])

    assert root_card.exists() and root_notes.exists()


def test_cleanup_recursive_under_unchecked_leaf(tmp_path: Path) -> None:
    _mk(tmp_path, "build/out")
    update_cards(tmp_path, ObsidianizeConfig(exclude=[]))
    out = tmp_path / "build" / "out"
    assert (out / "out.md").exists()

    summary = cleanup_excluded_artifacts(tmp_path, ["build"])
    assert not (out / "out.md").exists()
    assert not (out / "out_заметки.md").exists()
    assert "build/out/out.md" in summary.removed


def test_cleanup_dry_run_changes_nothing(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    update_cards(tmp_path, ObsidianizeConfig())
    docs = tmp_path / "docs"

    summary = cleanup_excluded_artifacts(tmp_path, ["docs"], dry_run=True)

    assert (docs / "docs.md").exists()
    assert (docs / "docs_заметки.md").exists()
    assert set(summary.removed) == {"docs/docs.md", "docs/docs_заметки.md"}


def test_cleanup_rejects_traversal_and_unknown_rels(tmp_path: Path) -> None:
    outside = _mk(tmp_path.parent, tmp_path.name + "_outside")
    update_cards(outside, ObsidianizeConfig())
    _mk(tmp_path, "docs")
    update_cards(tmp_path, ObsidianizeConfig())

    summary = cleanup_excluded_artifacts(tmp_path, ["../" + outside.name, "missing", ""])
    # traversal/missing ignored; root cleaned only
    assert ("../" + outside.name) not in " ".join(summary.removed)
    assert (outside / (outside.name + ".md")).exists()
    assert not (tmp_path / (tmp_path.name + ".md")).exists()


def test_obs_scan_reports_notes_count(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    _mk(tmp_path, "foreign")
    update_cards(tmp_path, ObsidianizeConfig())
    docs = tmp_path / "docs"
    (docs / "docs_обзор.md").write_text(
        "---\ntype: обзор\ngenerated: 2026-01-01 10:00\nmodel: m\n---\n\nОбзор\n",
        encoding="utf-8",
    )
    # foreign card is not ours: must not be counted as deletable notes
    foreign_dir = tmp_path / "foreign"
    (foreign_dir / "foreign.md").write_text("# чужая заметка\n", encoding="utf-8")
    (foreign_dir / "foreign_заметки.md").unlink()
    app = _ui_app(tmp_path)

    r = app.obs_scan(str(tmp_path))
    by_rel = {f["rel"]: f for f in r["folders"]}
    assert by_rel["docs"]["notes_count"] == 3  # card + notes + review
    assert by_rel["foreign"]["notes_count"] == 0
    assert by_rel[""]["notes_count"] == 2  # root card + root notes


def test_cleanup_ui_bridge(tmp_path: Path) -> None:
    _mk(tmp_path, "docs")
    update_cards(tmp_path, ObsidianizeConfig())
    app = _ui_app(tmp_path)
    docs = tmp_path / "docs"

    dry = app.obs_cleanup_excluded(
        {"path": str(tmp_path), "rels": ["docs"], "protect": [], "dry_run": True}
    )
    assert dry["ok"] is True and dry["count"] == 2
    assert (docs / "docs.md").exists()

    res = app.obs_cleanup_excluded({"path": str(tmp_path), "rels": ["docs"]})
    assert res["ok"] is True and res["count"] == 2
    assert not (docs / "docs.md").exists()
    assert not (docs / "docs_заметки.md").exists()

    bad = app.obs_cleanup_excluded({"path": str(tmp_path / "absent"), "rels": ["docs"]})
    assert bad["ok"] is False


def test_cleanup_ui_and_i18n_contract() -> None:
    root = Path(__file__).parent.parent
    web = root / "src" / "obsidianizer" / "web"
    html = (web / "app.html").read_text(encoding="utf-8")
    js = (web / "app.js").read_text(encoding="utf-8")
    i18n = (web / "i18n.js").read_text(encoding="utf-8")
    # no dedicated cleanup button: deletion is offered on unchecking a folder
    assert "btnObsCleanup" not in html
    assert "btnObsCleanup" not in js
    assert "runObsCleanup" not in js
    assert "obs_cleanup_excluded" in js
    assert "function obsOfferCleanup" in js
    assert "function obsDescendants" in js
    assert "obs.uncheck_delete_confirm_one" in js
    assert "obs.uncheck_delete_confirm_many" in js
    # the question is an in-app DOM modal, not native window.confirm
    assert 'id="confirmModal"' in html
    assert 'id="confirmText"' in html
    assert 'id="btnConfirmOk"' in html
    assert 'id="btnConfirmCancel"' in html
    assert "function uiConfirm" in js
    assert "obs.uncheck_delete_confirm_one" in i18n
    assert "modal.confirm_title" in i18n
    # Unchecking only MARKS folders: dry-run decides whether to ask, the
    # question is OK/Cancel, and nothing is deleted until Obsidianize.
    offer = js[js.find("function obsOfferCleanup"): js.find("function obsSetAll")]
    assert "obs_cleanup_excluded" in offer
    assert "dry_run: true" in offer
    assert "dry_run: false" not in offer
    assert 'uiConfirm(msg, "modal.ok")' in offer
    assert "window.confirm" not in offer
    assert "obsSelectionFresh" not in offer
    # Cancel restores the snapshot; OK only marks the folders (status warn)
    assert "obsChecked[k] = snapshot[k]" in offer
    assert 'setStatus(t("obs.cleanup_pending"' in offer
    # checking/unchecking cascades to the whole subtree (excluded stay off)
    start = js.find("box.onchange = function (e) {")
    assert start >= 0
    block = js[start: start + 1200]
    assert "obsSetBranch(rel, true)" in block
    assert "obsSetBranch(rel, false)" in block
    assert "obsOfferCleanup(obsDescendants(rel), snapshot)" in block
    # Obsidianize synchronizes: cleanup of unchecked/excluded first, then
    # update cards for the selected folders only.
    run = js[js.find("function runObs()"): js.find("function pickFolderObs")]
    assert "obs_cleanup_excluded" in run
    assert "dry_run: false" in run
    assert "protect: selection" in run
    assert "selection_provided: fresh" in run
    # Tri-state model: checked = Obsidianized, muted green = partially
    # Obsidianized, excluded = unchecked + disabled; exclusion always wins.
    assert "function obsRecomputeIndeterminate" in js
    assert "obsIndeterminate" in js
    assert "obs-indet" in js
    assert "disabled title=" in js
    assert "obsSetBranch" in js
    assert "row.excluded ? false : true" in js
    assert "obsPendingCleanupCount" in js
    assert "input[data-obs-check].obs-indet" in (web / "app.css").read_text(encoding="utf-8")
    # old button/confirm keys are gone from both language tables
    for key in (
        "obs.cleanup",
        "obs.cleanup_title",
        "obs.cleanup_none",
        "obs.cleanup_rescan",
        "obs.cleanup_nothing",
        "obs.cleanup_confirm",
        "obs.uncheck_confirm_one",
        "obs.uncheck_confirm_many",
    ):
        assert f'"{key}"' not in i18n, key
    for key in (
        "obs.uncheck_delete_confirm_one",
        "obs.uncheck_delete_confirm_many",
        "obs.cleanup_done",
        "obs.cleanup_skipped",
        "obs.cleanup_failed",
        "obs.indet_title",
        "obs.excluded_disabled",
        "obs.cleanup_pending",
        "obs.cleanup_pending_done",
        "status.obs_cleaning",
        "modal.confirm_title",
        "modal.ok",
    ):
        assert i18n.count(f'"{key}"') >= 2, key
