# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import hashlib
import io
import json
import zipfile

import pytest

from kannada_ocr import cli, fonts


class FakeClient:
    def __init__(self, archive: bytes):
        self.archive = archive
        self.urls = []

    def download(self, url, dest):
        self.urls.append(url)
        if dest.exists():
            return dest  # as Client.download does
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(self.archive if url.endswith(".zip") else b"font")
        return dest


def catalog(tmp_path, archive: bytes):
    spec = {
        "google": [{"files": ["https://example.org/ofl/Sample.ttf"]}],
        "nudi": {"archive": "http://example.org/Fonts.zip", "sha256": "0" * 64},
    }
    spec["nudi"]["sha256"] = hashlib.sha256(archive).hexdigest()
    path = tmp_path / "fonts.json"
    path.write_text(json.dumps(spec))
    return path


def zipped(name: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(f"Fonts/{name}", b"nudi")
    return buffer.getvalue()


def test_only_ofl_fonts_are_downloaded_by_default(tmp_path):
    client = FakeClient(zipped("Nudi.ttf"))
    fonts.download(client, tmp_path / "fonts", catalog(tmp_path, client.archive))
    assert client.urls == ["https://example.org/ofl/Sample.ttf"]
    assert not (tmp_path / "fonts" / "nudi").exists()


def test_the_kagapa_archive_is_extracted_only_when_its_hash_matches(tmp_path):
    client = FakeClient(zipped("Nudi.ttf"))
    spec = catalog(tmp_path, client.archive)
    fonts.download(client, tmp_path / "fonts", spec, kagapa=True)
    assert (tmp_path / "fonts" / "nudi" / "Nudi.ttf").read_bytes() == b"nudi"

    other = FakeClient(b"<html>parked domain</html>")
    with pytest.raises(ValueError, match="SHA-256"):
        fonts.download(other, tmp_path / "other", spec, kagapa=True)
    assert not (tmp_path / "other" / "nudi").exists()

    other.archive = client.archive
    fonts.download(other, tmp_path / "other", spec, kagapa=True)
    assert (tmp_path / "other" / "nudi" / "Nudi.ttf").exists()


def test_the_defaults_follow_the_released_models_recipe(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli, "cmd_synth", lambda args: seen.update(fonts=args.fonts))
    monkeypatch.setattr(
        cli,
        "cmd_tesstrain_gt",
        lambda args: seen.update(gt=(args.model, args.kagapa, args.lines, args.synth)),
    )
    monkeypatch.setattr(
        cli, "cmd_tesstune", lambda args: seen.update(tune=(args.model, args.learning_rate))
    )
    monkeypatch.setattr(cli, "cmd_tesstrain_pack", lambda args: seen.update(pack=args.model))
    for command in ("synth", "tesstrain-gt", "tesstune", "tesstrain-pack"):
        cli.main([command])
    assert seen == {
        "fonts": "ofl",
        "gt": ("kan_ft_ofl3", 0, "wikisource-lines-120", ["synth-v0", "synth-v1-ofl"]),
        "tune": ("kan_ft_ofl3", None),
        "pack": "kan_ft_ofl3",
    }


def test_nudi_font_sets_need_the_kagapa_download(tmp_path):
    with pytest.raises(SystemExit, match="kocr fonts --kagapa"):
        cli.main(["--data", str(tmp_path), "synth", "--fonts", "legacy"])


def test_revival_fonts_are_kept_only_when_their_hash_matches(tmp_path):
    client = FakeClient(b"")
    spec = json.loads(catalog(tmp_path, b"").read_text())
    url = "https://example.org/revival/Old%20Type.otf"
    spec["revival"] = {
        "families": [{"files": [url], "sha256": [hashlib.sha256(b"font").hexdigest()]}]
    }
    path = tmp_path / "fonts.json"
    path.write_text(json.dumps(spec))
    fonts.download(client, tmp_path / "fonts", path)
    assert (tmp_path / "fonts" / "revival" / "Old Type.otf").read_bytes() == b"font"

    spec["revival"]["families"][0]["sha256"] = ["0" * 64]
    path.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="SHA-256"):
        fonts.download(FakeClient(b""), tmp_path / "other", path)
    assert not (tmp_path / "other" / "revival" / "Old Type.otf").exists()


def fake_synth(tmp_path, monkeypatch, inventory):
    from kannada_ocr import corpus, synth, text

    def make(group):
        return fonts.Font(
            fonts.FontFace(tmp_path / group, group), group, fonts.OFL, None, group=group
        )

    seen = {}
    (tmp_path / "fonts" / "nudi").mkdir(parents=True)
    monkeypatch.setattr(corpus, "read_lines", lambda _: [("w", "ಕ")])
    monkeypatch.setattr(fonts, "inventory", lambda _: [make(g) for g in inventory])
    monkeypatch.setattr(fonts, "legacy_inventory", lambda _: [make("legacy")])
    monkeypatch.setattr(text, "to_nudi", lambda lines: lines)
    summary = dict.fromkeys(("samples", "skipped_missing_glyphs", "bytes", "stopped_early"), 0)
    monkeypatch.setattr(synth, "generate", lambda plan, *a, **k: seen.update(plan=plan) or summary)
    monkeypatch.setattr(synth, "preview", lambda *a: None)
    return seen


@pytest.mark.parametrize(
    ("choice", "groups"),
    [
        ("ofl", {"google"}),
        ("revival", {"revival"}),
        ("unicode", {"google", "nudi"}),
        ("all", {"google", "nudi", "legacy"}),
        ("legacy", {"legacy"}),
    ],
)
def test_font_choices_pick_their_groups(tmp_path, monkeypatch, choice, groups):
    seen = fake_synth(tmp_path, monkeypatch, ["google", "revival", "nudi"])
    cli.main(["--data", str(tmp_path), "synth", "--fonts", choice])
    assert {f.group for f in seen["plan"].fonts} == groups


def test_tracking_reaches_the_plan_for_shaped_fonts_only(tmp_path, monkeypatch):
    seen = fake_synth(tmp_path, monkeypatch, ["google", "revival", "nudi"])
    cli.main(["--data", str(tmp_path), "synth", "--fonts", "revival", "--tracking", "0.1"])
    assert seen["plan"].tracking == 0.1
    for choice in ("legacy", "all"):
        with pytest.raises(SystemExit, match="pull legacy"):
            cli.main(["--data", str(tmp_path), "synth", "--fonts", choice, "--tracking", "0.1"])


def test_revival_needs_the_revival_fonts(tmp_path, monkeypatch):
    fake_synth(tmp_path, monkeypatch, ["google", "nudi"])
    with pytest.raises(SystemExit, match="revival fonts"):
        cli.main(["--data", str(tmp_path), "synth", "--fonts", "revival"])


def test_the_catalog_pins_every_revival_font_and_names_its_license():
    spec = json.loads(fonts.CATALOG.read_text())
    for family in spec["revival"]["families"]:
        assert family["license"] == fonts.OFL
        assert len(family["files"]) == len(family["sha256"])
        assert all(
            "/raw/" in url and len(url.split("/raw/")[1].split("/")[0]) == 40
            for url in family["files"]
        )


def test_legacy_fonts_have_their_own_group():
    from conftest import FONTS

    legacy = fonts.legacy_inventory(FONTS, log=lambda *a: None)
    if not legacy:
        pytest.skip("the legacy Nudi fonts are not downloaded; run `uv run kocr fonts --kagapa`")
    assert {f.group for f in legacy} == {"legacy"}
