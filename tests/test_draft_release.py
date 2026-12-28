from pathlib import Path

import pytest

from publishing import draft_release


@pytest.fixture
def draft(monkeypatch, tmp_path):
    archive = tmp_path / "atlas-v0.1.0.zip"
    calls = []
    monkeypatch.setattr(draft_release, "clean_commit", lambda: "a" * 40)
    monkeypatch.setattr(draft_release, "read_version", lambda: "0.1.0")
    monkeypatch.setattr(draft_release, "verify_release",
                        lambda *args: {"asset_count": 5, "profile": "static"})
    monkeypatch.setattr(draft_release, "git", lambda *args: "a" * 40)
    monkeypatch.setattr(draft_release, "remote_tag_commit", lambda tag: "a" * 40)
    monkeypatch.setattr(draft_release.subprocess, "run",
                        lambda args, **kwargs: calls.append(args))
    return archive, calls


def test_draft_dry_run(draft):
    archive, calls = draft
    draft_release.create_draft(archive)
    assert not calls


def test_draft_upload_is_explicit_and_never_publishes(draft):
    archive, calls = draft
    draft_release.create_draft(archive, apply=True)
    assert len(calls) == 1
    assert calls[0][:4] == ["gh", "release", "create", "v0.1.0"]
    assert "--draft" in calls[0] and "--verify-tag" in calls[0]
    assert str(archive) in calls[0] and str(archive.with_suffix(".sha256")) in calls[0]


def test_wrong_remote_tag_prevents_upload(draft, monkeypatch):
    archive, calls = draft
    monkeypatch.setattr(draft_release, "remote_tag_commit", lambda tag: "b" * 40)
    with pytest.raises(ValueError, match="Remote"):
        draft_release.create_draft(archive, apply=True)
    assert not calls


def test_annotated_tag_uses_peeled_commit(monkeypatch):
    monkeypatch.setattr(draft_release, "git", lambda *args:
                        "b" * 40 + "\trefs/tags/v0.1.0\n" + "a" * 40 + "\trefs/tags/v0.1.0^{}")
    assert draft_release.remote_tag_commit("v0.1.0") == "a" * 40
