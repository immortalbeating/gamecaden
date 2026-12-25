"""Read-only media projections of verified review targets. No workflow writes."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import posixpath
import re
from urllib.parse import unquote, urlsplit

import review_entry
from overview_actions import ActionError, bounded_bytes, checked, file_sha, fingerprint, project_path
from overview_sources import IMAGE_TYPES, MAX_IMAGE_BYTES
from workflow_formats import canonical


def text(value, limit=160):
    return value[:limit] if isinstance(value, str) else ""


def group_id(item):
    value = item.get("group")
    return value if isinstance(value, str) else ""


def request_kind(item):
    if item.get("reviewPolicy") == "reference":
        return "reference"
    return item.get("reviewRequest", {}).get("kind", "catalog")


def summary(row, review):
    """Only metadata is needed at home. Read no media or source directories."""
    items = [item for item in review.manifest["items"] if item.get("candidates")]
    stamp = review.config.get("toolkit")
    requests = {}
    for item in review.manifest["items"]:
        kind = request_kind(item)
        requests[kind] = requests.get(kind, 0) + 1
    key = hashlib.sha256(canonical([row["entry"], row["manifest_sha256"], row.get("report")]).encode()).hexdigest()
    return {"key": key, "clientRevision": review.config_sha, "count": len(items), "groups": len({group_id(i) for i in items}),
            "versions": sum(len(i["candidates"]) for i in items),
            "requestKinds": requests,
            "requested": sum(requests.get(k, 0) for k in ("decision", "experience", "recheck")),
            "title": text(review.manifest["review"].get("title")) or row["title"],
            "version": text(stamp.get("version"), 60) if isinstance(stamp, dict) else ""}


def preview_source(row, candidate):
    """Select a hashed local raster. Never offer an arbitrary URL or active document."""
    media = candidate["media"]
    if media.get("kind") in ("image", "sprite"):
        name, sha = media.get("url"), candidate.get("sha256") or media.get("sha256")
        if media.get("sha256") and str(media["sha256"]).lower() != str(sha).lower():
            return None
    else:
        name, sha = media.get("poster"), media.get("posterSha256")
    if not isinstance(name, str) or not isinstance(sha, str) or not re.fullmatch(r"[\da-fA-F]{64}", sha):
        return None
    try:
        parts = urlsplit(name)
        path = unquote(parts.path, errors="strict")
    except (ValueError, UnicodeError):
        return None
    if (parts.scheme or parts.netloc or not path or path.startswith("//") or
            re.search(r"[:\\\x00-\x1f]", path)):
        return None
    # Normal parent references are relative to the prepared entry. Project guards
    # check the resulting components and reject links again at read time.
    relative = posixpath.normpath(path[1:] if path.startswith("/") else posixpath.join(row["entry"].replace("\\", "/"), path))
    if (".." in relative.split("/") or posixpath.splitext(relative)[1].lower() not in IMAGE_TYPES
            or any(x.lower() in {".git", ".game-workflow-io"} for x in relative.split("/"))):
        return None
    return relative, sha.lower()


@dataclass(frozen=True)
class Selection:
    target: dict
    config_sha: str
    item: str
    candidate: str
    image: tuple | None
    primary: bool


class Catalog:
    def __init__(self, root, secret):
        self.root, self.secret = root, secret
        self.selections = {}

    def current_preview(self, target, review):
        """Only the explicitly selected version, never the first catalog entry."""
        if not (target.get("current") and target.get("item") and target.get("candidate")):
            return None
        item = next((x for x in review.manifest["items"] if x["id"] == target["item"]), None)
        if item is None:
            return None
        candidate = next((c for c in item["candidates"] if c["id"] == target["candidate"]), None)
        if not candidate or candidate["media"]["kind"] not in ("image", "sprite"):
            return None
        info = self._candidate(target, review, item, candidate)
        if not info["preview"]:
            return None
        return {**info, "title": text(item.get("title")) or item["id"]}

    def _candidate(self, target, review, item, candidate):
        binding = [fingerprint("review", target), review.config_sha, item["id"], candidate["id"]]
        key = hmac.new(self.secret, canonical(binding).encode(), hashlib.sha256).hexdigest()
        image = preview_source(target, candidate)
        media = candidate["media"]
        self.selections[key] = Selection(target, review.config_sha, item["id"], candidate["id"], image,
                                         media.get("kind") in ("image", "sprite"))
        info = {"key": key, "id": candidate["id"], "label": text(candidate.get("label")) or candidate["id"],
                "kind": text(media["kind"], 40), "preview": bool(image),
                "reference": request_kind(item) == "reference" or candidate.get("reviewPolicy") == "reference"}
        if info["kind"] == "sprite":
            for field in ("frameWidth", "frameHeight", "frameCount"):
                value = media.get(field)
                if type(value) is int and 0 < value <= 65536:
                    info[field] = value
        return info

    def read(self, target, review):
        data = review.manifest
        groups = data.get("groups")
        labels = {g["id"]: text(g.get("label")) for g in (groups if isinstance(groups, list) else [])
                  if isinstance(g, dict) and isinstance(g.get("id"), str)}
        order = {key: i for i, key in enumerate(labels)}
        rows = []
        for item in data["items"]:
            if not item.get("candidates"):
                continue
            group = group_id(item)
            meta = item.get("meta")
            note = next((text(meta.get(k), 360) for k in ("description", "note", "说明")
                         if text(meta.get(k))), "") if isinstance(meta, dict) else ""
            row = {"id": item["id"], "title": text(item.get("title")) or item["id"],
                   "group": group, "groupLabel": labels.get(group) or group, "note": note,
                   "reference": item.get("reviewPolicy") == "reference", "requestKind": request_kind(item),
                   "candidates": []}
            row["candidates"] = [self._candidate(target, review, item, c) for c in item["candidates"]]
            rows.append(row)
        rows.sort(key=lambda item: order.get(item["group"], len(order)))
        return {"items": rows, **summary(target, review)}

    def selection(self, key, identity=None):
        value = self.selections.get(key)
        checked(value is not None and (identity is None or value.target["id"] == identity),
                "Reopen the registered catalog and select a version.", "candidate_missing", 404)
        return value

    def check_selection(self, value):
        # A missing optional poster or the overview's preview-size limit must
        # not prevent opening a legitimate version in the independent viewer.
        if not value.primary or not value.image:
            return
        relative, expected = value.image
        try:
            path = project_path(self.root, relative)
            checked(path.is_file() and file_sha(path) == expected,
                    "The registered image changed.", "review_changed")
            project_path(self.root, relative)
        except OSError as exc:
            raise ActionError("review_changed", "This image is unavailable.") from exc

    def preview(self, key):
        selection = self.selection(key)
        checked(selection.image, "No registered image preview.", "not_found", 404)
        row = selection.target
        try:
            entry = project_path(self.root, row["entry"])
            manifest = project_path(self.root, (entry / review_entry.MANIFEST).relative_to(self.root).as_posix())
            config = project_path(self.root, (entry / review_entry.CONFIG).relative_to(self.root).as_posix())
            relative, expected = selection.image
            path = project_path(self.root, relative)
            data = review_entry.bounded_project_file(self.root, path, MAX_IMAGE_BYTES)
            mime, magic = IMAGE_TYPES[path.suffix.lower()]
            checked(data.startswith(magic) and (mime != "image/webp" or data[8:12] == b"WEBP")
                    and hashlib.sha256(data).hexdigest() == expected,
                    "This preview no longer matches the registered version.", "review_changed")
            checked(hashlib.sha256(bounded_bytes(manifest)).hexdigest() == row["manifest_sha256"]
                    and hashlib.sha256(bounded_bytes(config, 65536)).hexdigest() == selection.config_sha,
                    "The prepared catalog has changed.", "review_changed")
            return data, mime
        except (ValueError, OSError, KeyError) as exc:
            raise ActionError("review_changed", "This preview is unavailable.") from exc
