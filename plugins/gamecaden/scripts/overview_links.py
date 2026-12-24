"""Bounded navigation from adopted design documents to their declared references."""
from __future__ import annotations

import hashlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from workflow_formats import WorkflowError, revision

MIB = 1024 * 1024
LIMITS = {"text": 2 * MIB, "html": 2 * MIB, "image": 8 * MIB, "video": 32 * MIB}
FORMATS = {".md": ("text", "text/plain"), ".txt": ("text", "text/plain"),
           ".html": ("html", "text/plain"), ".htm": ("html", "text/plain"),
           ".png": ("image", "image/png"), ".jpg": ("image", "image/jpeg"),
           ".jpeg": ("image", "image/jpeg"), ".webp": ("image", "image/webp"),
           ".mp4": ("video", "video/mp4"), ".webm": ("video", "video/webm")}


def evidence_bytes(guard, root, relative):
    """Only bounded passive formats, never a project root or a browser-provided path."""
    path = guard.path(relative, root)
    kind, mime = FORMATS[path.suffix.lower()]
    if not path.is_file() or path.stat().st_size > LIMITS[kind]:
        raise ValueError("File missing or exceeds the preview limit")
    with path.open("rb") as source:
        raw = source.read(LIMITS[kind] + 1)
    guard.path(path)
    if len(raw) > LIMITS[kind]:
        raise ValueError("Preview exceeds limit")
    if kind in ("text", "html"):
        if "\0" in raw.decode("utf-8-sig"):
            raise ValueError("Invalid text")
    elif not {
            "image/png": raw.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/jpeg": raw.startswith(b"\xff\xd8\xff"),
            "image/webp": raw[:4] == b"RIFF" and raw[8:12] == b"WEBP",
            "video/mp4": raw[4:8] == b"ftyp",
            "video/webm": raw.startswith(b"\x1a\x45\xdf\xa3")
    }.get(mime):
        raise ValueError("Not a supported media file")
    return raw


class HTMLExcerpt(HTMLParser):
    """Display static labels only. Scripts, styles and embedded URLs never run."""
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts, self.links = [], []
        self.anchor = None
        self.count = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "template", "svg", "button", "select", "textarea", "noscript"):
            self.hidden += 1
        elif tag == "a" and not self.hidden:
            self.anchor = (dict(attrs).get("href"), [])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "svg", "button", "select", "textarea", "noscript") and self.hidden:
            self.hidden -= 1
        if tag == "a" and self.anchor:
            href, labels = self.anchor
            self.anchor = None
            if href and len(href) <= 2048 and len(self.links) < 32:
                self.links.append((" ".join(labels)[:100], href))

    def handle_data(self, data):
        if self.hidden or not data.strip():
            return
        value = " ".join(data.split())
        if self.anchor:
            self.anchor[1].append(value)
        elif self.count < 12000:
            self.parts.append(value[:12000-self.count])
            self.count += len(value) + 1

    @classmethod
    def parse(cls, raw):
        reader = cls()
        try:
            reader.feed(raw.decode("utf-8-sig"))
            reader.close()
        except (AssertionError, ValueError):
            # Malformed markup is still available as the original plain text.
            return cls()
        return reader


class DocumentLinks:
    """Project-relative exact matches, not inferred associations or an asset scan."""
    def __init__(self, root, guard, rows, records):
        self.root, self.guard, self.rows = root, guard, rows
        self.hits = {}
        self.by_path = {}
        self.files = {}
        self.html = {}
        self.media_parents = {}
        self.indirect = set()
        self.registered = {Path(record["path"]).relative_to(root).as_posix(): record["revision"]
                           for record in records if record["interpretation"] == "native"
                           and Path(record["path"]).suffix.lower() == ".md"}
        self.budget = 48 * MIB
        self.remaining = 768
        for key, (row, _) in rows.items():
            if row["kind"] not in ("invalid_record", "asset"):
                self.by_path.setdefault(row["path"], []).append(key)

    def attach(self, source, links):
        result = []
        seen = set()
        for label, href, relative in links:
            if self.remaining <= 0 or len(result) >= 128:
                break
            if not relative or href in seen:
                continue
            seen.add(href)
            self.remaining -= 1
            found = self.by_path.get(relative)
            if found:
                if len(found) != 1:
                    continue
                key = found[0]
                kind = self.rows[key][0]["kind"]
            else:
                ref = self._evidence(relative)
                if not ref:
                    continue
                key, kind = ref
            link = {"id": key, "label": label[:100] or Path(relative).name,
                    "href": href, "fragment": urlsplit(href).fragment, "kind": kind}
            self.hits[source, href] = link
            result.append(link)
        if result:
            self.rows[source][0]["links"] = result

    def attach_media(self, resolve):
        """One bounded level of explicit media links inside a linked local HTML document."""
        direct = set(self.files)
        for key, anchors in self.html.items():
            entry = self.rows[key][0]
            selected, seen = [], set()
            for label, href in anchors:
                if len(selected) >= 8 or self.remaining <= 0:
                    break
                self.remaining -= 1
                target = resolve(entry["path"], href)
                if not target or target in seen or FORMATS.get(Path(target).suffix.lower(), ("",))[0] not in ("image", "video"):
                    continue
                seen.add(target)
                match = self._evidence(target)
                if match:
                    # A shared picture can have several independent source bindings.
                    alias = hashlib.sha256((key + "\0" + match[0]).encode()).hexdigest()
                    row, expected = self.rows[match[0]]
                    self.rows[alias] = ({**row, "id": alias}, expected)
                    self.media_parents[alias] = key
                    if target not in direct:
                        self.indirect.add(match[0])
                    selected.append({"id": alias, "kind": match[1], "label": label or Path(target).name,
                                     "href": href})
            if selected:
                entry["links"] = selected
        for hit in self.hits.values():
            if hit["kind"] == "html" and self.rows[hit["id"]][0].get("links"):
                hit["media"] = self.rows[hit["id"]][0]["links"]

    def _evidence(self, relative):
        if relative in self.files:
            return self.files[relative]
        path = Path(relative)
        # Never crawl directories, execute source code or load HTML dependencies.
        if (path.suffix.lower() not in FORMATS or len(self.files) >= 48 or
                len(path.parts) < 2 or (relative not in self.registered and path.parts[0] != "docs" and "evidence" not in path.parts[:-1])
                or any(part.startswith(".") or part.endswith((".", " ")) or
                       part.lower() in ("private", "node_modules") for part in path.parts)):
            return None
        try:
            physical = self.guard.path(relative, self.root)
            if not physical.is_file() or physical.stat().st_size > self.budget:
                return None
            raw = evidence_bytes(self.guard, self.root, relative)
        except (ValueError, WorkflowError, OSError):
            return None
        if len(raw) > self.budget:
            return None
        self.budget -= len(raw)
        expected = revision(raw)
        if relative in self.registered and expected != self.registered[relative]:
            raise ValueError("Linked document changed during refresh")
        key = hashlib.sha256(("evidence\0" + relative + "\0" + expected).encode()).hexdigest()
        kind, mime = FORMATS[path.suffix.lower()]
        self.rows[key] = ({"id": key, "kind": "evidence", "title": path.name, "path": relative,
                           "mediaKind": kind, "mime": mime}, expected)
        if kind == "html":
            parsed = HTMLExcerpt.parse(raw)
            self.html[key] = parsed.links
            self.rows[key][0]["excerpt"] = "\n".join(parsed.parts)
        self.files[relative] = key, kind
        return key, kind

    def verify(self):
        for relative, (key, _) in self.files.items():
            if revision(evidence_bytes(self.guard, self.root, relative)) != self.rows[key][1]:
                raise ValueError("Linked material changed while collecting the overview")
        for key in self.indirect:
            del self.rows[key]
