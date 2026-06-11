"""Pick and manage draft bundle folders — all images/audio live here, not in the app folder."""

from __future__ import annotations

import json
import os
import shutil

from PyQt6.QtWidgets import QFileDialog, QMessageBox, QWidget

from draft_bundle import (
    DRAFT_FORMAT_VERSION,
    AUDIO_SUBDIR,
    DRAFT_JSON_NAME,
    bundle_root_from_json,
    ensure_bundle_structure,
    prepare_draft_save_path,
)


def cleanup_stale_project_asset_dirs(app_root: str) -> None:
    """Remove legacy drafts/output folders inside the application directory."""
    app_root = os.path.abspath(app_root)
    for name in ("drafts", "output"):
        path = os.path.join(app_root, name)
        if os.path.isdir(path):
            try:
                shutil.rmtree(path)
                print(f"DEBUG: Removed stale project folder: {path}")
            except OSError as exc:
                print(f"DEBUG: Could not remove {path}: {exc}")


def pick_new_draft_folder(parent: QWidget, drafts_root: str) -> str | None:
    """Create a new draft bundle folder under *drafts_root* and write draft.json."""
    drafts_root = os.path.abspath(drafts_root or os.path.expanduser("~"))
    os.makedirs(drafts_root, exist_ok=True)

    path, _ = QFileDialog.getSaveFileName(
        parent,
        "Create new draft folder",
        os.path.join(drafts_root, "MyDraft.json"),
        "Draft (*.json);;All Files (*)",
    )
    if not path:
        return None
    if not path.lower().endswith(".json"):
        path += ".json"
    bundle_dir, json_path = prepare_draft_save_path(os.path.abspath(path))
    ensure_bundle_structure(bundle_dir)
    if not os.path.exists(json_path):
        payload = {
            "draft_format": DRAFT_FORMAT_VERSION,
            "voice_audio_folder": AUDIO_SUBDIR,
            "groups": [],
        }
        with open(json_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
    return json_path


def pick_draft_save_folder(parent: QWidget, start_dir: str) -> str | None:
    """Pick a draft bundle folder to save into; ensures images/ and audio/ exist."""
    start_dir = os.path.abspath(start_dir or os.path.expanduser("~"))
    if not os.path.isdir(start_dir):
        parent_dir = os.path.dirname(start_dir)
        start_dir = parent_dir if parent_dir and os.path.isdir(parent_dir) else os.path.expanduser("~")

    folder = QFileDialog.getExistingDirectory(
        parent,
        "Save draft to folder",
        start_dir,
        QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks,
    )
    if not folder:
        return None

    bundle_dir = os.path.abspath(folder)
    ensure_bundle_structure(bundle_dir)
    return os.path.join(bundle_dir, DRAFT_JSON_NAME)


def pick_existing_draft_folder(parent: QWidget, drafts_root: str) -> str | None:
    """Pick a draft bundle folder; return absolute path to draft.json inside it."""
    drafts_root = os.path.abspath(drafts_root or os.path.expanduser("~"))
    os.makedirs(drafts_root, exist_ok=True)

    folder = QFileDialog.getExistingDirectory(
        parent,
        "Select Draft Folder",
        drafts_root,
        QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks,
    )
    if not folder:
        return None

    bundle_dir = os.path.abspath(folder)
    json_path = os.path.join(bundle_dir, DRAFT_JSON_NAME)
    if not os.path.isfile(json_path):
        QMessageBox.warning(
            parent,
            "Draft Not Found",
            f"No {DRAFT_JSON_NAME} found in:\n{bundle_dir}",
        )
        return None

    ensure_bundle_structure(bundle_dir)
    return json_path


def pick_draft_workspace(parent: QWidget, drafts_root: str) -> str | None:
    """
    Ask the user to open an existing draft bundle or create a new one.

    Returns absolute path to draft.json, or None if cancelled.
    """
    drafts_root = os.path.abspath(drafts_root or os.path.expanduser("~"))
    os.makedirs(drafts_root, exist_ok=True)

    choice = QMessageBox(parent)
    choice.setWindowTitle("Draft folder")
    choice.setText(
        "Choose a draft folder to work in.\n\n"
        "Images and voice recordings are stored inside that folder only — "
        "nothing is saved inside the app project directory."
    )
    open_btn = choice.addButton("Open existing draft…", QMessageBox.ButtonRole.AcceptRole)
    new_btn = choice.addButton("Create new draft…", QMessageBox.ButtonRole.AcceptRole)
    choice.addButton(QMessageBox.StandardButton.Cancel)
    choice.exec()

    clicked = choice.clickedButton()
    if clicked is None or clicked == choice.button(QMessageBox.StandardButton.Cancel):
        return None

    if clicked == open_btn:
        return pick_existing_draft_folder(parent, drafts_root)

    return pick_new_draft_folder(parent, drafts_root)


def load_single_group_from_draft(draft_json_path: str) -> dict | None:
    """Load the first group from a draft.json file."""
    if not draft_json_path or not os.path.exists(draft_json_path):
        return None
    try:
        with open(draft_json_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None
    groups = data.get("groups", []) if isinstance(data, dict) else data
    if not groups:
        return None
    from draft_bundle import import_groups_images

    bundle_dir = bundle_root_from_json(draft_json_path)
    imported = import_groups_images([groups[0]], bundle_dir)
    return imported[0] if imported else None
