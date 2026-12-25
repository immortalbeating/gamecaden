"""Read-only overview of registered workflow sources and retained reviews."""
from __future__ import annotations

import hashlib
import hmac
import os
import posixpath
from pathlib import Path
import re
import secrets
from contextlib import contextmanager
from urllib.parse import unquote, urlsplit

from overview_actions import checked, project_path
from overview_links import DocumentLinks, evidence_bytes
from review_report import source_lines
from workflow_formats import WorkflowError, canonical, revision as content_revision, yaml_load
from workflow_navigation import headings
from workflow_read_model import WorkflowReadError, WorkflowReadModel

MAX_REVIEW_ENTRIES = 10000
MAX_REVIEW_BYTES = 2 * 1024 * 1024
MAX_EXTERNAL_BYTES = 8 * 1024 * 1024
PLAYTEST_HEADING = re.compile(
    r"^ {0,3}#{2,6}[ \t]+.+?[ \t]+<!-- gamecaden:playtest:(controls|checked|experience|limits) -->[ \t]*$"
)
CURRENT_GOAL = re.compile(
    r"(?:current|active) (?:delivery )?(?:objective|goal|work)|(?:当前|本轮|本阶段|在办)(?:交付)?(?:目标|工作)",
    re.I,
)
CURRENT_PROGRESS = re.compile(r"current progress(?: and (?:gaps|remaining work))?|当前推进(?:与欠项)?", re.I)


def document_preview(data):
    body = "\n".join(source_lines(data))
    title = next((item["text"] for item in headings(body) if item["level"] == 1), None)
    lines = narrative_lines(data)
    return (clean_text(title) if title else None, lines[0][1] if lines else "")


def report_play_build(lines):
    """Read only the report header. A marked baseline may use a localized label."""
    marker = "<!-- gamecaden:playtest:build -->"
    marked, legacy = set(), set()
    for line in lines:
        if re.match(r"^ {0,3}#{2,6}[ \t]", line):
            break
        if marker in line:
            prefix, _, suffix = line.partition(marker)
            field = re.fullmatch(r" {0,3}[^:：<>]+[:：](.*)", prefix)
            value = field[1].strip() if field else ""
            if (suffix.strip() or not 0 < len(value) <= 2048 or "<!--" in value
                    or any(ord(c) < 32 for c in value)):
                return {"playBuildError": True}
            marked.add(value)
        else:
            # Older templates also use the baseline field for narrative content versions.
            field = re.fullmatch(r" {0,3}(?:Baseline|基线)[ \t]*[:：][ \t]*"
                                 r"([A-Za-z0-9][A-Za-z0-9_.+-]{0,2047})[ \t]*", line, re.I)
            if field and field[1].lower() not in {"tbd", "unknown", "pending", "none"}:
                legacy.add(field[1])
    builds = marked or legacy
    if len(builds) > 1:
        return {"playBuildError": True}
    return {"playBuild": builds.pop()} if builds else {}


def playtest_summary(data):
    if b"<!-- gamecaden:playtest:" not in data:
        return {}
    groups = {}
    active = None
    for line in source_lines(data):
        if re.match(r"^ {0,3}#{1,6}[ \t]+", line):
            heading = PLAYTEST_HEADING.fullmatch(line)
            active = heading[1] if heading else None
        item = re.fullmatch(r"-[ \t]+(\S.*)", line)
        if active and item:
            rows = groups.setdefault(active, [])
            if len(rows) < 3:
                value = clean_text(item[1])
                rows.append(value if len(value) <= 240 else value[:239].rstrip() + "…")
    return groups


IMAGE_TYPES = {".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
               ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
               ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
               ".webp": ("image/webp", b"RIFF")}
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def clean_text(value):
    value = re.sub(r"<!--.*?-->", "", value)
    value = re.sub(r"<a\b[^>]*>\s*</a>", "", value, flags=re.I)
    value = re.sub(r"!?\[([^]]+)\]\([^)]+\)", r"\1", value)
    parts = re.split(r"(`+[^`\n]*`+)", value)
    for index, part in enumerate(parts):
        if index % 2:
            parts[index] = re.sub(r"^`+|`+$", "", part)
        else:
            part = re.sub(r"(?<!\w)(\*\*|__|~~)(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", part)
            part = re.sub(r"(?<!\w)(\*|_)(?=\S)([^\n]*?)(?<=\S)\1(?!\w)", r"\2", part)
            parts[index] = part
    value = "".join(parts)
    value = re.sub(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+)", "", value)
    return " ".join(value.split()).strip()


def narrative_lines(data, *, for_goal=False):
    result, section = [], ""
    for line in (goal_lines(data) if for_goal else current_lines(data)):
        if re.match(r"^\s*(?:<|>|\||---)", line):
            continue
        if re.match(r"^\s*#{1,6}\s", line):
            section = clean_text(line)
            continue
        value = clean_text(line)
        if not value or re.match(r"^(?:scope|baseline|prepared|status|reader|revision|hash|sha-?256|path|execution policy|执行策略|状态|读者|路径|版本|范围|基线|交付|生成时间)\s*[:：]", value, re.I):
            continue
        if re.fullmatch(r"(?:[\w./-]+|[0-9a-f]{32,})", value):
            continue
        result.append((section, value[:240]))
    return result


HISTORICAL = re.compile(
    r"^(?:历史(?:记录|版本|基线|阶段|里程碑|回顾|资料)?|旧版|示例|已归档|history|examples?|"
    r"(?:historical|previous|archived)(?: (?:milestones?|goals?|stages?|phases?|versions?|results?|records?))?)"
    r"(?:$|[\s·:：—-]+(?:$|[·:：—-]|[0-9]))", re.I,
)
STAGE = re.compile(r"^(?:current (?:stage|phase|milestone)|当前(?:阶段|里程碑))(?=[\s·:：—-])"
                   r"[\s·:：—-]+([^\s·:：—-].*)$", re.I)
LOCAL_LINK = re.compile(r"(?<!!)\[([^\]\n]{1,240})\]\((?:<([^>\n]{1,2048})>|([^\s()]{1,2048}))\)")


def current_lines(data):
    """Skip examples and retired sections, including nested apparent goals."""
    hidden = 7
    comment = False
    for line in source_lines(data):
        # The shared report reader preserves inline markers. They are not
        # evidence, even when a comment begins after prose and spans lines.
        if comment:
            _, end, line = line.partition("-->")
            if not end:
                continue
            comment = False
        if "<!--" in line:
            line = re.sub(r"<!--.*?-->", "", line)
            line, opening, _ = line.partition("<!--")
            comment = bool(opening)
        heading = re.match(r"^ {0,3}(#{1,6})\s+(.+)$", line)
        if heading and len(heading[1]) <= hidden:
            hidden = len(heading[1]) if HISTORICAL.search(clean_text(heading[2])) else 7
            if hidden != 7:
                yield "# —"
        if hidden == 7:
            yield line


def goal_lines(data):
    """Use the same scope for the heading, checkboxes and next-step links."""
    lines = list(current_lines(data))
    start = end = depth = None
    for index, line in enumerate(lines):
        heading = re.match(r"^ {0,3}(#{1,6})\s+(.+)$", line)
        if not heading:
            continue
        level, name = len(heading[1]), clean_text(heading[2])
        if depth is not None and level <= depth and end is None:
            end = index
        if STAGE.fullmatch(name):
            if start is not None:
                return []  # Several current tracks cannot establish a single priority.
            start, depth = index, level
    return lines[start:end]


def visible_links(line):
    """Ignore comments, indented examples and inline code when building navigation."""
    if line.startswith(("    ", "\t")):
        return iter(())
    visible = re.sub(r"<!--.*?(?:-->|$)|\x60+[^\x60]*(?:\x60+|$)", "", line)
    return LOCAL_LINK.finditer(visible)


def local_target(base, link):
    """Only match a declared document link to a project-relative inventory path."""
    try:
        parts = urlsplit(link)
        name = unquote(parts.path, errors="strict")
    except (ValueError, UnicodeError):
        return None
    if (parts.scheme or parts.netloc or parts.query or not name or name.startswith("/")
            or re.search(r"%[0-9a-fA-F]{2}", name) or any(ord(c) < 32 for c in link)
            or any(c in name for c in "\\:\0") or any(ord(c) < 32 for c in name)):
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(base), name))
    if any(part.lower() in {"..", ".git", ".game-workflow-io"} for part in path.split("/")):
        return None
    return path


def document_links(base, data):
    for line in current_lines(data):
        for match in visible_links(line):
            href = match[2] or match[3]
            target = base if href.startswith("#") else local_target(base, href)
            if target:
                yield clean_text(match[1]), href, target


def work_excerpt(body):
    """Display the author's words, never infer a lifecycle or sign-off from prose."""
    if not body:
        return None
    # Bound processing for long working logs. An oversized document keeps its
    # source action and can declare its summary near the beginning.
    note = fallback = None
    section = ""
    for line in current_lines(body[:32000].encode("utf-8")):
        if re.match(r"^ {0,3}#{1,6}\s", line):
            section = clean_text(line)
            continue
        if not line.strip() or re.match(r"^\s*(?:<|>|\||---|- \[[ xX]\])", line):
            continue
        value = clean_text(line)
        if not value:
            continue
        if len(value) > 180:
            value = value[:179].rstrip() + "…"
        if re.search(r"(?:[A-Za-z]:[/\\]|/(?:home|Users)/|\\{2}[\w.-]+\\|\b[0-9a-f]{32,}\b)", value, re.I):
            continue
        if re.match(r"^(?:当前结论|当前进展|current (?:status|result|progress))\b", value, re.I):
            return value
        label = re.sub(r"^(?:S|M)[- ]?\d+(?:\.\d+)*\s+", "", section, flags=re.I)
        label = re.split(r"\s*(?:·|—|\s-\s)\s*", label, maxsplit=1)[0]
        if re.fullmatch(r"当前续接|current continuation", label, re.I):
            return value
        if re.fullmatch(r"当前(?:进展|安排|结论|入口|实施与复核)|本轮结果|current (?:progress|status|plan)|(?:current )?results?", label, re.I):
            note = note or value
            section = ""
        if not re.fullmatch(r"[\w\-./\\ ]+", value):
            fallback = value
    return note or (fallback if len(body) <= 32000 else None)


def link_work(narrative, sections, rows):
    """Resolve only unique, directly linked Tasks and Epics in the stated next step."""
    goal = narrative.get("objective")
    if not goal:
        return
    paths = {}
    for row in sections["work"]:
        if row["kind"] in ("task", "epic"):
            paths.setdefault(row["path"], []).append(row["id"])
    base = rows[goal["source_id"]][0]["path"]
    selected = []
    for link in goal.pop("_links", []):
        matches = paths.get(local_target(base, link), ())
        if len(matches) == 1 and matches[0] not in selected:
            selected.append(matches[0])
    if selected:
        goal["work_ids"] = selected


def objective_details(data, identity):
    section, level, conditions, next_text = None, None, [], None
    total = met = 0
    links = []
    stage = None
    seen_goal = False
    for line in goal_lines(data):
        heading = re.match(r"^ {0,3}(#{1,6})\s+(.+?)\s*$", line)
        if heading:
            name = clean_text(heading[2])
            depth = len(heading[1])
            if match := STAGE.fullmatch(name):
                stage = match[1][:120]
            if CURRENT_GOAL.fullmatch(name):
                if seen_goal:
                    break
                seen_goal = True
                next_text, links = None, []
                section, level = "objective", depth
            elif re.fullmatch(r"next(?: action| step)?|下一步|后续行动", name, re.I):
                section, level = "next", depth
            elif section == "objective" and depth > level and re.fullmatch(r"(?:completion|exit|acceptance) conditions|(?:完成|出口|验收)条件", name, re.I):
                pass
            else:
                section, level = None, None
            continue
        if section == "objective":
            check = re.match(r"^\s*[-*+]\s+\[([ xX])\]\s+(.+)$", line)
            if check:
                value = clean_text(check[2])
                if value:
                    checked = check[1].lower() == "x"
                    total += 1
                    met += int(checked)
                    if len(conditions) < 8:
                        conditions.append({"text": value[:240], "checked": checked})
        elif section == "next":
            value = clean_text(line)
            if not value or re.match(r"^\s*(?:<|>|\||---|\x60{3}|~~~)", line):
                if next_text is not None:
                    section = None
                continue
            if next_text is None:
                next_text = {"text": value[:240], "source_id": identity}
            elif len(next_text["text"]) < 240:
                next_text["text"] = (next_text["text"] + " " + value)[:240]
            else:
                continue
            links.extend(m[2] or m[3] for m in visible_links(line) if len(links) < 20)
    return {"conditions": conditions, "condition_count": total, "conditions_met": met, "next": next_text,
            "_links": links, **({"stage": stage} if stage else {})}


def roadmap_systems(data, identity, origin="roadmap"):
    systems, columns, section = [], None, ""
    for line in current_lines(data):
        if line.startswith(("    ", "\t")):
            columns = None
            continue
        heading = re.match(r"^ {0,3}#{1,6}\s+(.+)", line)
        if heading:
            section = clean_text(heading[1])
            columns = None
            continue
        if not line.strip().startswith("|"):
            columns = None
            # Legacy heading-only milestones state goals, not current evidence.
            if origin == "roadmap" and re.match(r"^M[- ]?\d+\b", section, re.I):
                match = re.match(r"^\s*(?:目标|goal|objective)\s*[:：]\s*(.+)", line, re.I)
                if match:
                    systems.append({"title": section[:120], "text": clean_text(match[1])[:240],
                                    "source_id": identity, "source_role": origin, "kind": "scope"})
            continue
        raw_cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
        cells = [clean_text(cell.replace(r"\|", "|")) for cell in raw_cells]
        if columns is None:
            title_pattern = (r"里程碑|milestone|产品成果|玩家成果|product outcomes?|player outcomes?" if origin == "roadmap"
                             else r"系统|玩法|system|feature|gameplay")
            title_col = next((i for i, x in enumerate(cells) if re.search(title_pattern, x, re.I)), None)
            judgment_col = next((i for i, x in enumerate(cells) if i != title_col and re.search(
                r"当前判断|整体判断|current (?:assessment|judgment)|recorded (?:status|outcome)", x, re.I)), None)
            if judgment_col is None:
                judgment_col = next((i for i, x in enumerate(cells) if i != title_col and re.search(
                    r"当前依据|现状|证据|依据|current evidence|evidence|basis|status", x, re.I)), None)
            plan_col = next((i for i, x in enumerate(cells) if i != title_col and re.search(
                r"成果定义|预期成果|expected outcome|outcome definition", x, re.I)), None)
            gap_col = next((i for i, x in enumerate(cells) if i not in (title_col, judgment_col) and re.search(r"缺口|欠项|gap|limitations?", x, re.I)), None)
            if judgment_col is not None and re.search(r"expected|planned|future|预计|预期|计划|未来", cells[judgment_col], re.I):
                judgment_col = None
            if title_col is not None and (judgment_col is not None or plan_col is not None):
                columns = (title_col, judgment_col, plan_col, gap_col)
            continue
        if max(index for index in columns if index is not None) >= len(cells) or all(re.fullmatch(r"[-: ]+", cell or " ") for cell in cells):
            continue
        title = cells[columns[0]]
        judgment = cells[columns[1]] if columns[1] is not None else ""
        if judgment.strip().lower() in ("-", "—", "–", "n/a", "na"):
            judgment = ""
        plan = cells[columns[2]] if columns[2] is not None else ""
        gap = cells[columns[3]] if columns[3] is not None else ""
        if not title or not (judgment or plan):
            continue
        item = {"title": title[:120], "text": (judgment or plan)[:240], "source_id": identity,
                "source_role": origin, "kind": "record" if judgment else "scope"}
        if judgment and plan:
            item["plan"] = plan[:240]
        if gap and gap not in ("-", "—"):
            item["gap"] = gap[:240]
        # A row can also link archive comparisons, plans and remaining gaps.
        # Only the recorded status or evidence cell can supply a lead preview.
        evidence = raw_cells[columns[1]] if judgment else ""
        item["_evidence"] = {m[2] or m[3] for m in visible_links(evidence.strip())}
        item["_links"] = [m[2] or m[3] for m in visible_links(line)][:12]
        systems.append(item)
        if len(systems) == 8:
            break
    return systems


def roadmap_assessment(data, identity):
    active, level, result = False, 0, []
    for line in current_lines(data):
        heading = re.match(r"^ {0,3}(#{1,6})\s+(.+)", line)
        if heading:
            depth = len(heading[1])
            title = clean_text(heading[2])
            if re.search(r"当前整体判断|整体判断与欠项|current overall assessment|overall assessment and gaps", title, re.I):
                active, level = True, depth
            elif active and depth <= level:
                active = False
            continue
        if active and not re.match(r"^\s*(?:<|>|\||---)", line):
            value = clean_text(line)
            if value:
                result.append({"text": value[:240], "source_id": identity})
                if len(result) == 6:
                    break
    return result


def bounded_image(guard, path):
    path = guard.path(path)
    with path.open("rb") as stream:
        data = stream.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise SourceError("output_too_large", "Image exceeds the size limit", 413)
    guard.path(path)
    return data


def review_image(data, report, root, guard):
    candidates, sections, marked, has_marker = [], {}, False, False
    for line in source_lines(data):
        heading = re.match(r"^ {0,3}(#{1,6})\s+", line)
        if heading:
            depth = len(heading[1])
            sections = {key: value for key, value in sections.items() if key < depth}
            sections[depth] = clean_text(line)
        marker = "<!-- gamecaden:overview-image -->" in line
        has_marker |= marker
        explicit = marker or marked
        matches = list(re.finditer(r"!?\[([^]]+)\]\(([^)]+)\)", line))
        for match in matches:
            label, link = match.groups()
            context = " ".join(sections.values()) + " " + label
            if not explicit and re.search(r"历史|概念|参考|history|historical|concept|reference|previous", context, re.I):
                continue
            score = (100 if explicit else 30 if re.search(r"宽屏|全景|实景|wide|full.scene|panorama", label, re.I) else
                     20 if re.search(r"实机|截图|画面|screenshot|gameplay|capture|in.game", context, re.I) else 0)
            if not explicit and re.search(r"入口截图|面板截图|entry.check|overview|panel", label, re.I):
                score = 0
            if score:
                candidates.append((score, label, link))
        marked = marker and not matches
    for score, label, link in sorted(candidates, key=lambda item: -item[0]):
        if has_marker and score != 100:
            continue
        try:
            parsed = urlsplit(link.strip().strip("<>"))
            if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
                continue
            raw = unquote(parsed.path)
            if not raw or "\\" in raw or raw.startswith("/"):
                continue
            path = guard.path(report.parent / raw)
            if not path.is_file() or path.suffix.lower() not in IMAGE_TYPES or path.stat().st_size > MAX_IMAGE_BYTES:
                continue
            image = bounded_image(guard, path)
            mime, magic = IMAGE_TYPES[path.suffix.lower()]
            if len(image) > MAX_IMAGE_BYTES or not image.startswith(magic) or (mime == "image/webp" and image[8:12] != b"WEBP"):
                continue
            return {"path": path.relative_to(root).as_posix(), "digest": content_revision(image),
                    "mime": mime, "label": clean_text(label)[:120]}
        except (WorkflowError, WorkflowReadError, OSError, ValueError):
            continue
    return None


class SourceError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


class OverviewSources:
    def __init__(self, mapping: Path, delivery_root: Path, registered_reports=(), media_secret=None,
                 parse_cache=None, *, project_root=None):
        try:
            # A running entry can outlive its original mapping. Recheck each
            # component before opening it, using the host's bound root.
            if project_root is not None:
                mapping = project_path(project_root, Path(mapping).relative_to(project_root).as_posix())
            else:
                mapping = Path(mapping).resolve(strict=True)
            doc = yaml_load(mapping.read_text(encoding="utf-8-sig"))
            declared = mapping.parent / doc["project"]["root"]
            if project_root is not None:
                checked(Path(os.path.abspath(declared)) == project_root, "The workspace belongs to another project.")
                self.root = project_root
            else:
                self.root = declared.resolve(strict=True)
            self.model = WorkflowReadModel(self.root, workspace=mapping, parse_cache=parse_cache)
            self.delivery_root = self.model._project().path(delivery_root, self.root)
        except (WorkflowError, WorkflowReadError, OSError, KeyError, TypeError, ValueError) as exc:
            raise SourceError(getattr(exc, "code", "invalid_scope"), str(exc)) from exc
        self._rows = {}
        self._revision = None
        self._review_inventory = None
        self.registered_reports = registered_reports
        self.media_secret = media_secret or secrets.token_bytes(32)

    def _review_locations(self, guard):
        paths = {}
        rounds = {}

        def register(scope, round_name, path, digest=None, build=None):
            if build and not digest:
                raise SourceError("invalid_scope", "A registered report play build requires its SHA-256")
            identity = (scope.casefold(), round_name)
            previous = paths.get(path)
            another_report = identity in rounds and rounds[identity] != path
            another_round = previous and (previous[0].casefold(), previous[1]) != identity
            another_digest = previous and previous[2] and digest and previous[2] != digest
            another_build = previous and previous[3] and build and previous[3] != build
            if another_report or another_round or another_digest or another_build:
                raise SourceError("round_conflict", f"Conflicting report registrations for {scope}/{round_name}: {path}", 409)
            rounds[identity] = path
            paths[path] = (scope, round_name, digest or (previous[2] if previous else None),
                           build or (previous[3] if previous else None))

        root = guard.path(self.delivery_root / "reviews")
        if root.exists() and not root.is_dir():
            raise SourceError("invalid_scope", "Review root is not a directory")
        count = 0
        for scope in sorted(root.iterdir()) if root.is_dir() else ():
            count += 1
            if count > MAX_REVIEW_ENTRIES:
                raise SourceError("too_many_records", "Review discovery exceeds its limit", 413)
            scope = guard.path(scope)
            if not scope.is_dir():
                continue
            for round_dir in sorted(scope.iterdir()):
                count += 1
                if count > MAX_REVIEW_ENTRIES:
                    raise SourceError("too_many_records", "Review discovery exceeds its limit", 413)
                if not re.fullmatch(r"r[1-9][0-9]*", round_dir.name):
                    continue
                round_dir = guard.path(round_dir)
                if not round_dir.is_dir():
                    continue
                path = guard.path(round_dir / "review.md")
                if path.is_file():
                    register(scope.name, round_dir.name, path)
        for row in self.registered_reports:
            register(row["scope"], row["round"], guard.path(row["path"], self.root), row.get("sha256"), row.get("play_build_id"))
        return paths

    def _review_files(self, guard, selected=None):
        return {path: (*binding, path.is_file())
                for path, binding in self._review_locations(guard).items()
                if selected is None or path.relative_to(self.root).as_posix() == selected}

    def _reviews(self, guard, files=None):
        result, diagnostics = [], []
        if files is None:
            files = self._review_files(guard)
        for path, (scope, round_name, expected, build, present) in files.items():
            rel = path.relative_to(self.root).as_posix()
            if not present:
                diagnostics.append({"code": "report_missing", "path": rel, "message": f"Registered report is missing: {rel}"})
                continue
            if path.stat().st_size > MAX_REVIEW_BYTES:
                raise SourceError("output_too_large", "Review exceeds the size limit", 413)
            data = guard.read_bytes(path)
            if len(data) > MAX_REVIEW_BYTES:
                raise SourceError("output_too_large", "Review exceeds the size limit", 413)
            try:
                data.decode("utf-8-sig")
            except UnicodeError:
                diagnostics.append({"code": "report_invalid", "path": rel, "message": f"Report must be UTF-8: {rel}"})
                continue
            rev = content_revision(data)
            if expected and rev != "sha256:" + expected:
                diagnostics.append({"code": "report_changed", "path": rel,
                                    "message": f"The report differs from its registered version: {rel}"})
                continue
            key = hashlib.sha256(("review\0" + rel).encode()).hexdigest()
            row = {"id": key, "title": scope + " / " + round_name,
                   "status": "", "path": rel, "kind": "review",
                   "group": scope, "meta": {"round": round_name}}
            row["headline"], row["summary"] = document_preview(data)
            lines = list(source_lines(data))
            row.update(report_play_build(lines))
            if build:
                if row.get("playBuildError") or (row.get("playBuild") is not None and row["playBuild"] != build):
                    row["playBuildConflict"] = True
                else:
                    row["playBuild"] = build
            scope_line = re.search(r"(?im)^[ \t]*(?:scope|范围)[ \t]*[:：][ \t]*([^\n。；;]+)",
                                   "\n".join(lines))
            if scope_line:
                description = re.split(r"[,，]\s*(?:original|source|原始|任务|详见|见\s*\[)",
                                       scope_line[1], maxsplit=1, flags=re.I)[0]
                row["summary"] = clean_text(description)[:240]
            playtest = playtest_summary(data)
            if playtest:
                row["playtest"] = playtest
            result.append((row, rev))
        return result, diagnostics

    @contextmanager
    def checked_delivery_inventory(self, selected=None):
        """Keep the report binding and its observed bytes valid across target checks."""
        guard = self.model._project()
        files = self._review_files(guard, selected)
        yield self._reviews(guard, files)
        if self._review_files(guard, selected) != files:
            raise SourceError("revision_conflict", "Delivery report registration or availability changed during preflight", 409)
        try:
            guard.check_snapshot()
        except WorkflowError as exc:
            raise SourceError(exc.code, str(exc), 409) from exc

    def delivery_inventory(self, selected=None):
        with self.checked_delivery_inventory(selected) as inventory:
            return inventory

    def summary(self):
        try:
            model = WorkflowReadModel(self.root, workspace=self.model.workspace, parse_cache=self.model._parse_cache)
            with model._collect_snapshot(include_records=True) as (snapshot, scanned):
                guard = model._project()
                work_bodies = {(str(r.path), r.id): r.body for r in scanned if r.kind in ("task", "epic")}
                excerpt_budget = 2 * 1024 * 1024
                inventory = self._reviews(guard)
                reviews, review_diagnostics = inventory
                sections = {key: [] for key in ("design", "work", "assets", "issues", "deliveries", "external_sources")}
                rows = {}
                previews = 0
                narrative_candidates = []
                external_paths, external_all = set(), {}
                # Explicit raw collections are reading links. A Task or Epic role
                # on their directory does not turn their files into native rows.
                seen_paths = set()
                for source, entry in zip(guard.sources, guard.source_inventory()):
                    for name in entry.get("files", ()):
                        if name in seen_paths:
                            continue
                        seen_paths.add(name)
                        if source.get("format") != "external":
                            continue
                        try:
                            path = guard.path(name)
                            external_paths.add(name)
                            reason = ("missing" if not path.is_file() else "unsupported_type"
                                      if path.suffix.lower() not in (".md", ".txt", ".json", ".yaml", ".yml")
                                      else "too_large" if path.stat().st_size > MAX_EXTERNAL_BYTES else None)
                            external_all[name] = (source, reason)
                        except (WorkflowError, OSError, ValueError):
                            continue
                external_ids = {}
                for record in snapshot["records"]:
                    source, reason = external_all.get(record["path"], (None, None))
                    if source and record.get("interpretation") == "raw":
                        reason = reason or (record.get("external_status") or {}).get("reason")
                        if reason:
                            external_all[record["path"]] = (source, reason)
                            continue
                        identity = record["key"]
                        title = Path(record["path"]).name if source["kind"] == "collection" else source.get("id")
                        row = {"id": identity, "title": title or record["title"], "status": "",
                               "path": Path(record["path"]).relative_to(self.root).as_posix(), "kind": "external",
                               "meta": {"role": source.get("role", ""), "scope": source.get("scope", ""), "readable": True, "unavailable_reason": None}}
                        sections["external_sources"].append(row)
                        rows[identity] = (row, record["revision"])
                        external_ids[record["path"]] = identity
                        continue
                    if record["path"] in external_paths and record.get("interpretation") == "raw":
                        continue
                    kind = record["record_type"]
                    section = ({"vision": "design", "spec": "design", "roadmap": "design",
                                "development-plan": "design", "task": "work", "epic": "work",
                                "asset": "assets"}).get(kind)
                    if not section:
                        continue
                    meta = record.get("metadata") or {}
                    if kind == "asset":
                        meta = {key: meta[key] for key in ("id", "title", "purpose", "candidates", "selected_uses") if key in meta}
                    row = {"id": record["key"], "title": record["title"],
                           "status": meta.get("status") or "", "path": Path(record["path"]).relative_to(self.root).as_posix(),
                           "kind": kind, "meta": meta}
                    if section == "work" and excerpt_budget > 0:
                        body = work_bodies.get((record["path"], meta.get("id")))
                        if body:
                            excerpt_budget -= min(32000, len(body))
                            excerpt = work_excerpt(body)
                            if excerpt and excerpt != row["title"]:
                                row["excerpt"] = excerpt
                    if section == "design" and previews < 128:
                        path = guard.path(row["path"], self.root)
                        if path.suffix.lower() == ".md" and path.stat().st_size <= 256 * 1024:
                            data = guard.read_bytes(path)
                            if content_revision(data) != record["revision"]:
                                raise SourceError("revision_conflict", "Design source changed during refresh", 409)
                            title, row["summary"] = document_preview(data)
                            narrative_candidates.append((kind, row["id"], narrative_lines(
                                data, for_goal=kind in ("roadmap", "development-plan")), data))
                            row["title"] = title or row["title"]
                            previews += 1
                    sections[section].append(row)
                    if kind in ("roadmap", "development-plan"):
                        sections["work"].append(row.copy())
                    if kind == "task" and (meta.get("kind") == "bug" or "bug" in (meta.get("labels") or [])):
                        sections["issues"].append(row.copy())
                    rows[row["id"]] = (row, record["revision"])
                for name, (source, reason) in external_all.items():
                    if name in external_ids:
                        continue
                    identity = hashlib.sha256(("external\0" + name).encode("utf-8")).hexdigest()
                    external_ids[name] = identity
                    sections["external_sources"].append({
                        "id": identity, "title": source.get("id", ""), "status": "", "kind": "external",
                        "path": Path(name).relative_to(self.root).as_posix(),
                        "meta": {"role": source.get("role", ""), "scope": source.get("scope", ""),
                                 "readable": False, "unavailable_reason": reason or "unavailable"}})
                for original_row, rev in reviews:
                    row = original_row.copy()
                    report = guard.path(row["path"], self.root)
                    image = review_image(guard.read_bytes(report), report, self.root, guard)
                    if image:
                        row["_image"] = image
                    sections["deliveries"].append(row)
                    rows[row["id"]] = (row, rev)
                order = {"vision": 0, "spec": 1, "roadmap": 2, "development-plan": 3}
                sections["design"].sort(key=lambda row: order[row["kind"]])
                navigation = DocumentLinks(self.root, guard, rows, snapshot["records"])
                # Reserve the first slots for the roadmap, not a large background spec.
                for kind, identity, _, body in sorted(narrative_candidates, key=lambda item: item[0] != "roadmap"):
                    navigation.attach(identity, document_links(rows[identity][0]["path"], body))
                try:
                    navigation.attach_media(local_target)
                    navigation.verify()
                except (OSError, WorkflowError, ValueError) as exc:
                    raise SourceError("revision_conflict", "Linked material changed during refresh", 409) from exc
                guard.check_snapshot()
                for row in sections["deliveries"]:
                    image = row.get("_image")
                    if image and content_revision(bounded_image(guard, guard.path(image["path"], self.root))) != image["digest"]:
                        raise SourceError("revision_conflict", "Image changed during refresh", 409)
                diagnostics = []
                revisions = {item["ref"].get("path"): item["revision"] for item in snapshot["source_revisions"]}
                for original in snapshot["diagnostics"]:
                    diagnostic = original.copy()
                    target = dict(diagnostic.get("target") or {})
                    original_path = target.get("path")
                    identity = external_ids.get(original_path)
                    if identity:
                        diagnostic["source_id"] = identity
                    if original_path:
                        try:
                            candidate_path = Path(original_path).relative_to(self.root)
                            if ".." in candidate_path.parts:
                                raise ValueError("Outside the project")
                            relative = candidate_path.as_posix()
                        except (ValueError, TypeError):
                            target.pop("path", None)
                        else:
                            target["path"] = relative
                            diagnostic["path"] = relative
                        diagnostic["target"] = target
                    code = diagnostic.get("code")
                    if code == "unsupported_format" and identity:
                        source = external_all.get(original_path)
                        diagnostic["category"] = "external_original" if source and not source[1] else "unreadable"
                    elif code == "invalid_record":
                        diagnostic["category"] = "invalid_record"
                        expected = revisions.get(original_path)
                        if diagnostic.get("path") and expected:
                            locator = hashlib.sha256(("invalid\0" + original_path).encode("utf-8")).hexdigest()
                            diagnostic["record_id"] = locator
                            rows[locator] = ({"id": locator, "title": "Invalid record", "status": "",
                                              "kind": "invalid_record", "path": diagnostic["path"], "meta": {}}, expected)
                    elif code in ("not_found", "read_failed", "unsupported_format"):
                        diagnostic["category"] = "unreadable"
                    # Parser and OS exceptions can contain absolute local paths.
                    if original_path and not (diagnostic.get("details") or {}).get("errors"):
                        diagnostic["message"] = {"invalid_record": "Native record could not be parsed",
                                                 "unreadable": "Source could not be read",
                                                 "external_original": "Original source has no structural adapter"}.get(
                                                     diagnostic.get("category"), "Source discovery reported a problem")
                    diagnostics.append(diagnostic)
                material = {"sources": snapshot["source_revisions"], "sections": sections,
                            "reviews": [(row["id"], rev) for row, rev in reviews],
                            "diagnostics": diagnostics + review_diagnostics, "complete": snapshot["complete"]}
                if self._reviews(model._project()) != inventory:
                    raise SourceError("revision_conflict", "Reviews changed during discovery", 409)
                digest = content_revision(canonical(material).encode("utf-8"))
                narrative = {"vision": None, "objective": None, "systems": [], "assessment": []}
                progress, objectives, tracks = [], [], []
                narrative_candidates.sort(key=lambda item: {"vision": 0, "spec": 1, "roadmap": 2, "development-plan": 3}.get(item[0], 4))
                for kind, identity, lines, data in narrative_candidates:
                    if kind == "vision" and lines and narrative["vision"] is None:
                        narrative["vision"] = {"text": lines[0][1], "source_id": identity}
                    if kind not in ("roadmap", "development-plan"):
                        continue
                    headings = [clean_text(line) for line in current_lines(data)
                                if re.match(r"^ {0,3}#{1,6}\s", line)]
                    stages = [match[1][:120] for title in headings if (match := STAGE.fullmatch(title))]
                    if len(stages) > 1 or sum(bool(CURRENT_GOAL.fullmatch(title)) for title in headings) > 1:
                        for label in stages or [rows[identity][0]["title"]]:
                            tracks.append({"text": label, "source_id": identity})
                        continue
                    for section, value in lines:
                        label, *description = re.split(r"[:：]", value, maxsplit=1)
                        if (description and description[0].strip() and CURRENT_PROGRESS.fullmatch(section)
                                and label.strip().casefold() in ("进行中", "in progress")):
                            progress.append({"text": description[0].strip(), "source_id": identity})
                        if description and CURRENT_GOAL.fullmatch(label.strip()) and description[0].strip():
                            value = description[0].strip()
                        elif not (CURRENT_GOAL.fullmatch(section) or
                                  re.match(r"^(?:本轮交付|当前交付|this delivery\b|current delivery\b)", value, re.I)):
                            continue
                        objectives.append({"text": value, "source_id": identity, **objective_details(data, identity)})
                        break
                if len(objectives) == 1 and not tracks:
                    narrative["objective"] = objectives[0]
                    link_work(narrative, sections, rows)
                elif tracks or len(objectives) > 1 or len(progress) > 1:
                    narrative["parallel_tracks"] = True
                    candidates = tracks + (objectives or progress)
                    narrative["tracks"] = [{k: item[k] for k in ("text", "source_id")} for item in candidates[:8]]
                    narrative["track_count"] = len(candidates)
                elif progress:
                    narrative["progress"] = progress[0]
                for kind, identity, lines, data in narrative_candidates:
                    if kind == "roadmap":
                        narrative["assessment"].extend(roadmap_assessment(data, identity))
                # Prefer explicit recorded systems, while retaining distinct sources.
                source_counts = {}
                for origin in ("spec", "roadmap"):
                    for kind, identity, lines, data in narrative_candidates:
                        if kind != origin:
                            continue
                        for system in roadmap_systems(data, identity, origin):
                            if source_counts.get(identity, 0) >= 6 or len(narrative["systems"]) >= 8:
                                break
                            evidence = system.pop("_evidence", set())
                            linked = [{**navigation.hits[identity, href], "evidence": href in evidence}
                                      for href in dict.fromkeys(system.pop("_links", []))
                                      if (identity, href) in navigation.hits]
                            if linked:
                                system["links"] = linked
                            narrative["systems"].append(system)
                            source_counts[identity] = source_counts.get(identity, 0) + 1
                # Vision entries are scope, not evidence of implementation.
                for kind, identity, lines, data in narrative_candidates:
                    if narrative["systems"] or narrative["assessment"] or kind != "vision":
                        continue
                    added = 0
                    for section, value in lines:
                        parts = re.split(r"[：:]", value, maxsplit=1)
                        if (len(parts) != 2 or not 2 <= len(parts[0]) <= 30
                                or not re.search(r"gameplay|combat|movement|system|feature|战斗|玩法|系统|机制|操作|反馈|构型|成长|战役|挑战", section + " " + value, re.I)
                                or re.search(r"不纳入|现实差距|边界|候选|excluded|out of scope|limitations", parts[0], re.I)):
                            continue
                        narrative["systems"].append({"title": parts[0], "text": parts[1].strip(),
                                                     "source_id": identity, "source_role": "vision", "kind": "scope"})
                        added += 1
                        if added == 2:
                            break
                    if added:
                        break
                media = {}
                for row in sections["deliveries"]:
                    image = row.pop("_image", None)
                    if image:
                        media_id = hmac.new(self.media_secret, canonical([row["id"], image]).encode("utf-8"), hashlib.sha256).hexdigest()
                        media[media_id] = (row["id"], image)
                        row["image"] = {"id": media_id, "label": image["label"]}
                    else:
                        row["image"] = None
            self.model = model
            self._rows, self._revision, self._review_inventory, self._media = rows, digest, inventory, media
            self._media_parents = navigation.media_parents
            diagnostics = diagnostics + review_diagnostics
            if not snapshot["complete"]:
                diagnostics.append({"code": "incomplete", "message": "Structured source coverage is incomplete"})
            coverage = {"structured": sum(r.get("interpretation") != "raw" for r in snapshot["records"]),
                        "originals": sum(r["meta"]["readable"] for r in sections["external_sources"]),
                        "unavailable": sum(not r["meta"]["readable"] for r in sections["external_sources"]),
                        "complete": bool(snapshot["complete"] and not diagnostics)}
            return {"project": {k: snapshot["project"][k] for k in ("id", "name")}, "coverage": coverage,
                    "revision": digest, "sections": sections, "narrative": narrative, "diagnostics": diagnostics}
        except SourceError:
            raise
        except (WorkflowError, WorkflowReadError, OSError, ValueError) as exc:
            raise SourceError(getattr(exc, "code", "read_failed"), str(exc), getattr(exc, "status", 409)) from exc

    def _require_revision(self, revision):
        if self._revision is None or revision != self._revision:
            raise SourceError("revision_conflict", "Overview revision is stale", 409)

    def check_revision(self, revision: str):
        self._require_revision(revision)
        try:
            self.model.check_snapshot()
            guard = self.model._project()
            if self._reviews(guard) != self._review_inventory:
                raise SourceError("revision_conflict", "Reviews changed since overview", 409)
            return guard
        except (WorkflowError, WorkflowReadError, OSError, ValueError) as exc:
            raise SourceError(getattr(exc, "code", "read_failed"), str(exc), getattr(exc, "status", 409)) from exc

    def evidence(self, identity: str, revision: str, *, binary=False):
        guard = self.check_revision(revision)
        row, expected = self._rows.get(identity, ({}, None))
        if row.get("kind") != "evidence" or binary != (row.get("mediaKind") in ("image", "video")):
            raise SourceError("not_found", "Unknown evidence target", 404)
        try:
            raw = evidence_bytes(guard, self.root, row["path"])
            if content_revision(raw) != expected:
                raise SourceError("revision_conflict", "Evidence has changed since the snapshot", 409)
            parent = self._media_parents.get(identity)
            if parent:
                document, version = self._rows[parent]
                if content_revision(evidence_bytes(guard, self.root, document["path"])) != version:
                    raise SourceError("revision_conflict", "Referenced media has a different parent document", 409)
            self.model.check_snapshot()
            guard.check_snapshot()
            if binary:
                return raw, row["mime"]
            text = raw.decode("utf-8-sig")
            return {**row, "text": text, "source_revision": expected}
        except (WorkflowError, WorkflowReadError, ValueError, OSError) as exc:
            raise SourceError("revision_conflict", "The evidence is no longer available", 409) from exc

    def media(self, identity: str, revision: str):
        if self._rows.get(identity, ({},))[0].get("kind") == "evidence":
            return self.evidence(identity, revision, binary=True)
        guard = self.check_revision(revision)
        if identity not in self._media:
            raise SourceError("not_found", "Unknown overview image", 404)
        report_id, item = self._media[identity]
        row, expected = self._rows[report_id]
        try:
            report = guard.path(row["path"], self.root)
            image = guard.path(item["path"], self.root)
            for _ in range(2):
                with report.open("rb") as stream:
                    report_data = stream.read(MAX_REVIEW_BYTES + 1)
                if len(report_data) > MAX_REVIEW_BYTES or content_revision(report_data) != expected:
                    raise SourceError("revision_conflict", "Report changed since overview", 409)
                data = bounded_image(guard, image)
                if content_revision(data) != item["digest"]:
                    raise SourceError("revision_conflict", "Image changed since overview", 409)
            guard.path(report)
            guard.check_snapshot()
            return data, item["mime"]
        except SourceError:
            raise
        except (WorkflowError, WorkflowReadError, OSError, ValueError) as exc:
            raise SourceError("revision_conflict", "Image changed since overview", 409) from exc

    def read(self, id: str, revision: str):
        self._require_revision(revision)
        if id not in self._rows:
            raise SourceError("not_found", "Unknown overview source", 404)
        row, expected = self._rows[id]
        if row["kind"] == "evidence":
            return self.evidence(id, revision)
        try:
            guard = self.model._project()
            path = guard.path(row["path"], self.root)
            limit = MAX_EXTERNAL_BYTES if row["kind"] == "external" else MAX_REVIEW_BYTES
            if path.stat().st_size > limit:
                raise SourceError("output_too_large", "Source exceeds the size limit", 413)
            if row["kind"] == "external":
                with path.open("rb") as stream:
                    data = stream.read(limit + 1)
                guard.path(path)
            else:
                data = guard.read_bytes(path)
            if len(data) > limit or content_revision(data) != expected:
                raise SourceError("revision_conflict", "Source changed while reading", 409)
            text = data.decode("utf-8-sig")
            self.check_revision(revision)
            guard.check_snapshot()
            return {**row, "text": text, "source_revision": expected}
        except SourceError:
            raise
        except FileNotFoundError as exc:
            raise SourceError("revision_conflict", "Overview source no longer exists in this snapshot. Refresh the overview.", 409) from exc
        except UnicodeError as exc:
            raise SourceError("invalid_encoding", "Source is not UTF-8 text", 415) from exc
        except (WorkflowError, WorkflowReadError, OSError) as exc:
            raise SourceError(getattr(exc, "code", "read_failed"), str(exc), getattr(exc, "status", 409)) from exc
