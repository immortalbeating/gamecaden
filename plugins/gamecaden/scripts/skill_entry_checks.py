"""Validate the published Skill entry metadata and local section links."""

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


_FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')
_LINK = re.compile(r'(?<!!)\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+[^)]*)?\)')


def _prose(text, *, keep_inline=False):
    """Skip code examples when collecting links or heading lines."""
    lines, fence = [], None
    for line in text.splitlines():
        match = _FENCE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not line[match.end():].strip():
                fence = None
            lines.append('')
        elif fence is not None:
            lines.append('')
        else:
            lines.append(line if keep_inline else re.sub(r'(`+).*?\1', '', line))
    return re.sub(r'<!--.*?-->', '', '\n'.join(lines), flags=re.S)


def _anchors(text):
    text = _prose(text, keep_inline=True)
    anchors = set(re.findall(r'<a\b[^>]*\b(?:id|name)\s*=\s*["\']([^"\']+)["\']', _prose(text), re.I))
    used = set()
    for heading in re.findall(r'^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$', text, re.M):
        heading = re.sub(r'<[^>]+>', '', heading)
        heading = re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')
        candidate, count = heading, 0
        while candidate in used:
            count += 1
            candidate = f'{heading}-{count}'
        used.add(candidate)
        anchors.add(candidate)
    return anchors


def _description(frontmatter):
    fields = list(re.finditer(r'^description[ \t]*:[ \t]*(.*)$', frontmatter, re.M))
    if len(fields) != 1:
        return False
    match = fields[0]
    header = match.group(1).strip()
    continuation = []
    for line in frontmatter[match.end():].splitlines():
        if line and not line.startswith((' ', '\t')):
            break
        continuation.append(line.strip())
    if re.fullmatch(r'[|>](?:[1-9][+-]?|[+-][1-9]?)?(?:[ \t]+#.*)?', header):
        return any(continuation)

    value = '\n'.join([header, *continuation]).strip()
    if value.startswith(('"', "'")):
        quoted = re.fullmatch(r"""(?:"((?:[^"\\]|\\.)*)"|'((?:[^']|'')*)')[ \t]*(?:#[^\n]*)?""", value, re.S)
        if not quoted:
            return False
        double, single = quoted.groups()
        if single is not None:
            return bool(single.strip())
        try:
            return bool(json.loads('"' + double + '"').strip())
        except json.JSONDecodeError:
            # YAML also accepts multiline text and escapes outside the JSON subset.
            return bool(double.strip())
    value = re.sub(r'(?m)(?:^|[ \t]+)#[^\n]*', '', value).strip()
    return bool(value and value.lower() not in ('null', 'true', 'false', '~')
                and not re.fullmatch(r'[-+]?\d+(?:\.\d+)?', value)
                and not re.search(r':(?:\s|$)', value) and not value.startswith(('[', '{', '- ')))


def validate_skill_entries(root: Path, entries: list[Path]) -> None:
    """Raise ValueError for invalid entry descriptions or local section references."""
    root = root.resolve()
    sections = {}
    for entry in entries:
        path = (root / entry).resolve()
        source = path.relative_to(root).as_posix()
        try:
            content = path.read_text(encoding='utf-8-sig')
        except OSError as exc:
            raise ValueError(f'{source}: cannot read entry: {exc}') from exc
        front = re.match(r'\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)', content, re.S)
        if not front or not _description(front.group(1)):
            raise ValueError(f'{source}: description must be a non-empty string')
        for link in _LINK.finditer(_prose(content[front.end():])):
            target = link.group(1) or link.group(2)
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.fragment:
                continue
            destination = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
            if destination.suffix.lower() != '.md':
                continue
            if not destination.is_relative_to(root):
                raise ValueError(f'{source}: section target {target} is outside the root')
            if destination not in sections:
                try:
                    sections[destination] = _anchors(destination.read_text(encoding='utf-8-sig'))
                except OSError as exc:
                    raise ValueError(f'{source}: section target {target} cannot be read') from exc
            if unquote(parsed.fragment) not in sections[destination]:
                raise ValueError(f'{source}: section target {target} not found')
