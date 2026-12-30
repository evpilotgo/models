#!/usr/bin/env python3
"""
Builds the two model lists from this repo's releases. Run by .github/workflows/build-lists.yml.

evpilot_models_chestnut.json      our models. The comma's model picker reads this.
driving_models_chestnut_vNN.json  sunnypilot's Chestnut models plus ours. The sunnylink dashboard reads this.

A published release with one .pkl file is a model. Its title is the name in the picker. Drafts, pre-releases and releases
without a .pkl are left out. Taking a model off the list puts everyone who drives it back on the default model.
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
REPO = os.environ.get("GITHUB_REPOSITORY", "evpilotgo/models")
OURS = "evpilot_models_chestnut.json"
# the versions our branches use (MODEL_URL_CHESTNUT in openpilot/sunnypilot/models/fetcher.py). Keep old ones for old branches
SUNNYPILOT_VERSIONS = ["driving_models_chestnut_v28.json"]
SUNNYPILOT_URL = "https://raw.githubusercontent.com/sunnypilot/sunnypilot-models/refs/heads/gh-pages/docs"
# what these compiled files are. Must match REQUIRED_JSON_VERSION in openpilot/sunnypilot/models/helpers.py
KIND = {"is_20hz": True, "is_big": True, "environment": "development", "runner": "tinygrad", "minimum_selector_version": "21",
        "generation": "12", "build_time": "", "overrides": {"folder": "EVPilot Models", "lat": ".0", "long": ".3"}}


def fetch(url: str, token: str | None = None):
  headers = {"Accept": "application/vnd.github+json"} if "api.github.com" in url else {}
  if token:
    headers["Authorization"] = f"Bearer {token}"
  with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
    return json.load(r)


def entry(release: dict, index: int) -> dict | None:
  """The list entry for a release, or None if it isn't a model. Raises if it looks like one but can't be used."""
  files = [a for a in release["assets"] if a["name"].endswith(".pkl")]
  if release["draft"] or release["prerelease"] or not files:
    return None
  tag = release["tag_name"]
  if len(files) != 1:
    raise ValueError(f"{tag}: attach one .pkl, found {len(files)}")
  file = files[0]
  if file["state"] != "uploaded":
    raise ValueError(f"{tag}: the file is still uploading")
  if not re.fullmatch(r"[A-Za-z0-9]+", tag):
    raise ValueError(f"{tag}: use only letters and numbers in the tag")
  sha256 = (file.get("digest") or "").removeprefix("sha256:")
  if not re.fullmatch(r"[0-9a-f]{64}", sha256):
    raise ValueError(f"{tag}: GitHub gave no sha256 for the file")
  # the name on the comma has the start of the sha256, so a comma that compiled it already has the file
  named = re.fullmatch(r"driving_local_[A-Za-z0-9_]+_([0-9a-f]{8})_tinygrad\.pkl", file["name"])
  if named and named[1] != sha256[:8]:
    raise ValueError(f"{tag}: {file['name']} isn't the file its name says. Attach it again")
  file_name = file["name"] if named else f"driving_local_{tag.lower()}_{sha256[:8]}_tinygrad.pkl"
  return {"short_name": f"L{tag.upper()}", "display_name": (release["name"] or tag).strip(), "ref": f"local-{sha256}", "index": index, **KIND,
          "models": [{"type": "chunked", "artifact": {"file_name": file_name,
                                                      "download_uri": {"url": file["browser_download_url"], "sha256": sha256}}}]}


def build(releases: list[dict], errors: list[str]) -> dict:
  bundles: list[dict] = []
  for release in sorted(releases, key=lambda r: r["published_at"] or ""):
    try:
      new = entry(release, 1000 + len(bundles))
      if new is None:
        continue
      if any(b["ref"] == new["ref"] or b["short_name"] == new["short_name"] for b in bundles):
        raise ValueError(f"{release['tag_name']}: the same model or tag is already listed")
      bundles.append(new)
    except ValueError as e:
      errors.append(str(e))
  return {"bundles": bundles}


def combine(sunnypilot: dict, ours: dict) -> dict:
  if not sunnypilot.get("bundles"):
    raise ValueError("sunnypilot's list is empty")
  refs = {b.get("ref") for b in sunnypilot["bundles"]}
  names = {b["short_name"] for b in sunnypilot["bundles"]}
  return {**sunnypilot, "bundles": sunnypilot["bundles"] + [b for b in ours["bundles"] if b["ref"] not in refs and b["short_name"] not in names]}


def write(path: Path, data: dict) -> None:
  text = json.dumps(data, indent=2) + "\n"
  if not path.is_file() or path.read_text() != text:
    path.write_text(text)
    print(f"updated {path.name}: {len(data['bundles'])} models")


def main() -> int:
  errors: list[str] = []
  releases = fetch(f"https://api.github.com/repos/{REPO}/releases?per_page=100", os.environ.get("GITHUB_TOKEN"))
  ours = build(releases, errors)
  if not ours["bundles"]:
    print("::error::no models found, lists left alone")
    return 1
  # a release with a problem mustn't take its model away from people who drive it
  old = json.loads((ROOT / OURS).read_text())["bundles"] if (ROOT / OURS).is_file() else []
  published = {r["tag_name"].upper() for r in releases if not r["draft"] and not r["prerelease"]}
  lost = [b["short_name"] for b in old if b["short_name"][1:] in published and b["ref"] not in {n["ref"] for n in ours["bundles"]}]
  if errors and lost:
    print(f"::error::lists left alone, {', '.join(lost)} would be dropped: {'; '.join(errors)}")
    return 1
  write(ROOT / OURS, ours)
  for name in SUNNYPILOT_VERSIONS:
    try:
      write(ROOT / name, combine(fetch(f"{SUNNYPILOT_URL}/{name}"), ours))
    except Exception as e:
      errors.append(f"{name}: {e}")
  for e in errors:
    print(f"::error::{e}")
  return 1 if errors else 0


if __name__ == "__main__":
  sys.exit(main())
