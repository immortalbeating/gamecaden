"""Read localized AR review items and their linked material from a delivery report."""
from __future__ import annotations

from pathlib import Path
import json
import re
from urllib.parse import quote, unquote, urlsplit, urlunsplit


FRONT = re.compile(r"\A---\n(.*?)\n---(?:\n|$)", re.S)
ITEMS_HEADING = re.compile(r"^ {0,3}#{2,6}[ \t]+.+?[ \t]+<!-- gamecaden:review:items -->[ \t]*$")
TABLE_CELL = re.compile(r"((?:\\.|[^|\\])*)\|")
OPTION_BREAK = re.compile(r"<br\s*/?>", re.I)
LINK = re.compile(r"\[([^\]\n]+)\]\((?:<([^>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))\)")
CYCLE = re.compile(r"^ {0,3}<!-- gamecaden:review:cycle (.+) -->[ \t]*$")
RESPONSE = re.compile(r"^ {0,3}<!-- gamecaden:review:response (.+) -->[ \t]*$")
CANDIDATES = re.compile(r"^ {0,3}<!-- gamecaden:review:candidates (.+) -->[ \t]*$")
REQUEST = re.compile(r"^ {0,3}<!-- gamecaden:review:request (.+) -->[ \t]*$")
MAX_REPORT_BYTES = 2 * 1024 * 1024


def source_lines(data):
    """Visible document lines, including the report's inline presentation markers."""
    body = data.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    front = FRONT.match(body)
    if front:
        body = body[front.end():]
    fence = None
    hidden_until = None
    for line in body.splitlines():
        stripped = line.strip()
        if hidden_until:
            if hidden_until in stripped:
                hidden_until = None
            continue
        if fence:
            if re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*", line):
                fence = None
            continue
        opening = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
        if opening:
            fence = opening[1]
            yield ""
            continue
        if stripped.startswith("<!-- workflow:record "):
            hidden_until = "<!-- workflow:endrecord "
        elif stripped == "<!-- workflow:governance -->":
            hidden_until = "<!-- workflow:endgovernance -->"
        elif stripped.startswith("<!--") and "-->" not in stripped:
            hidden_until = "-->"
        if hidden_until:
            yield ""
            continue
        yield line


def table_cells(line):
    text = line.strip()
    if not text.startswith("|") or not text.endswith("|"):
        raise ValueError("Use a pipe table with six columns under the review items marker.")
    cells = [match[1].replace(r"\|", "|").strip() for match in TABLE_CELL.finditer(text, 1)]
    if len(cells) != 6:
        raise ValueError("Expected six review item columns.")
    return cells


def report_refs(cell, report, root):
    refs = []
    for match in LINK.finditer(cell):
        url = match[2] or match[3]
        parts = urlsplit(url)
        if parts.scheme:
            if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
                raise ValueError(f"Unsupported review link: {url}")
        else:
            if parts.netloc or "\\" in unquote(url) or "\0" in unquote(url):
                raise ValueError(f"Invalid local review link: {url}")
            link_path = unquote(parts.path)
            target = (root / link_path.lstrip("/") if link_path.startswith("/") else
                      report.parent / link_path if link_path else report).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f"Missing or out-of-project review reference: {url}")
            path = quote(parts.path or report.name, safe="/%:@!$&'()*+,;=-._~")
            url = urlunsplit(("", "", path, parts.query, parts.fragment))
        refs.append({"label": match[1], "url": url})
    if cell not in {"", "—", "-"} and not refs:
        raise ValueError("Use Markdown links in the source and evidence column.")
    return refs


def read_review_items(root: Path, report: Path, data: bytes | None = None):
    """Read a single marked table; the report remains independently readable Markdown."""
    root, report = root.resolve(), report.resolve()
    if not report.is_relative_to(root) or report.stat().st_size > MAX_REPORT_BYTES:
        raise ValueError("Expected a project review report of at most 2 MiB.")
    if data is None:
        data = report.read_bytes()
    if len(data) > MAX_REPORT_BYTES:
        raise ValueError("Review report exceeds 2 MiB.")
    data.decode("utf-8-sig")
    visible = list(source_lines(data))
    requests, cycles, responses, attachments = {}, {}, {}, set()
    for line in visible:
        if line.lstrip().startswith(("<!-- gamecaden:review:response", "<!-- gamecaden:review:candidates")):
            is_response = line.lstrip().startswith("<!-- gamecaden:review:response")
            marker = (RESPONSE if is_response else CANDIDATES).fullmatch(line)
            value = json.loads(marker[1]) if marker else None
            label = value.pop("item", None) if isinstance(value, dict) else None
            if not isinstance(label, str) or not label.strip() or label in (responses if is_response else attachments):
                raise ValueError("Invalid or repeated review response/candidates marker.")
            if is_response:
                responses[label] = value
            else:
                if value:
                    raise ValueError("A candidates marker accepts only item.")
                attachments.add(label)
            continue
        if line.lstrip().startswith("<!-- gamecaden:review:cycle"):
            marker = CYCLE.fullmatch(line)
            cycle = json.loads(marker[1]) if marker else None
            item = cycle.pop("item", None) if isinstance(cycle, dict) else None
            if not isinstance(item, str) or not item.strip() or item in cycles:
                raise ValueError("A review cycle needs one distinct item label.")
            cycles[item] = cycle
            continue
        if not line.lstrip().startswith("<!-- gamecaden:review:request"):
            continue
        marker = REQUEST.fullmatch(line)
        if not marker:
            raise ValueError("Invalid review request marker.")
        request = json.loads(marker[1])
        subjects = request.pop("items", None) if isinstance(request, dict) else None
        if not isinstance(subjects, list) or not subjects:
            raise ValueError("A review request needs a nonempty list of item labels.")
        if 'batchId' in request:
            raise ValueError("A report batch is identified by its own item list.")
        if 'batch' in request and isinstance(subjects[0], str):
            request['batchId'] = 'report:' + subjects[0]
        for subject in subjects:
            if not isinstance(subject, str) or not subject or subject in requests:
                raise ValueError("Invalid or repeated review request label.")
            requests[subject] = request
    lines = iter(visible)
    items, labels = [], set()
    found = False
    for line in lines:
        if not ITEMS_HEADING.fullmatch(line):
            continue
        if found:
            raise ValueError("A report has one marked review items table.")
        found = True
        header = next((row for row in lines if row.strip()), "")
        table_cells(header)
        if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in table_cells(next(lines, ""))):
            raise ValueError("Invalid review table separator.")
        for row in lines:
            if not row.strip().startswith("|"):
                if ITEMS_HEADING.fullmatch(row):
                    raise ValueError("A report has one marked review items table.")
                break
            label, title, position, alternatives, evidence, impact = table_cells(row)
            if not label or not title or label in labels or label == "@general":
                raise ValueError(f"Missing or duplicate review item identity or question: {label!r}")
            labels.add(label)
            options = [option.strip() for option in OPTION_BREAK.split(alternatives)
                       if option.strip() not in {"", "-", "—"}]
            if len(set(options)) != len(options):
                raise ValueError(f"Duplicate alternatives for review item {label}.")
            items.append({"id": label, "title": title, "refs": report_refs(evidence, report, root),
                          "question": {"position": "" if position in {"—", "-"} else position,
                                       "options": options, "impact": "" if impact in {"—", "-"} else impact}})
    if requests.keys() - labels:
        raise ValueError("Review request references an unknown item.")
    if cycles.keys() - labels:
        raise ValueError("Review cycle references an unknown item.")
    if (responses.keys() | attachments) - labels:
        raise ValueError("Review response or candidates references an unknown item.")
    for item in items:
        if item["id"] in responses:
            if item["question"]["options"]:
                raise ValueError("Response choices must be explicit; leave legacy alternatives empty.")
            item["question"]["response"] = responses[item["id"]]
        if item["id"] in attachments:
            item["_attachCandidates"] = True
        if item["id"] in cycles:
            item["reviewCycle"] = cycles[item["id"]]
        if item["id"] in requests:
            request = requests[item["id"]]
            if request.get("kind") == "reference":
                item["reviewPolicy"] = "reference"
            item["reviewRequest"] = request
    return items
