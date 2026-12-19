"""Measure selected working files. Print JSON without changing the project."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import heapq
import json
import os
from pathlib import Path
import stat


def now():
    return datetime.now(timezone.utc).isoformat()


def excluded(info, device):
    attributes = getattr(info, "st_file_attributes", 0)
    if stat.S_ISLNK(info.st_mode) or attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return "link_or_reparse_point"
    if attributes & stat.FILE_ATTRIBUTE_OFFLINE:
        return "offline"
    if info.st_dev != device:
        return "other_device"
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        return "special_file"
    return None


def git_entry(name):
    return name.rstrip(" .").casefold() == ".git"


def identity(info):
    return info.st_dev, info.st_ino


def check_scope_identities(root, selected, directories):
    """Path spelling alone cannot establish disjointness on a case-insensitive mount."""
    roots, ancestors = set(), set()
    file_names = defaultdict(list)
    for scope, info in selected.items():
        parents = {directories[root / part] for part in scope.parents}
        if roots.intersection(parents):
            raise ValueError("Select distinct, non-overlapping scopes.")
        key = identity(info)
        if stat.S_ISDIR(info.st_mode):
            if key in roots or key in ancestors:
                raise ValueError("Select distinct, non-overlapping scopes.")
            roots.add(key)
        elif info.st_ino:
            file_names[directories[root / scope.parent], key].append(scope)
        ancestors.update(parents)

    # Different hard links are valid paths. Only inspect entry names when the
    # same file identity is explicitly selected twice in the same directory.
    for paths in file_names.values():
        if len(paths) < 2:
            continue
        names = {p.name for p in paths}
        if len(names) != len(paths) or selected[paths[0]].st_nlink < len(paths):
            raise ValueError("Select distinct file entries.")
        with os.scandir(root / paths[0].parent) as entries:
            for entry in entries:
                names.discard(entry.name)
                if not names:
                    break
        if names:
            raise ValueError("Use the distinct on-disk names of the selected hard links.")


def selected_paths(project_root, scopes):
    root = Path(project_root)
    if not root.is_absolute() or ".." in root.parts or root.drive.startswith("\\\\"):
        raise ValueError("Use an absolute local project root without parent traversal.")
    for path in (root, *scopes):
        names = path.parts[1:] if path.anchor else path.parts
        if any(git_entry(p) or (os.name == "nt" and (":" in p or p.endswith((" ", "."))))
               for p in names):
            raise ValueError("Git metadata and ambiguous Windows names are outside the inventory.")
    if os.name == "nt":
        root = Path("\\\\?\\" + str(root))
    directories = {}
    for ancestor in (*reversed(root.parents), root):
        info = ancestor.lstat()
        if excluded(info, info.st_dev) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Use a project directory without linked or offline ancestors.")
        directories[ancestor] = identity(info)
    device = info.st_dev
    selected = {}
    for scope in scopes:
        if scope.anchor or ".." in scope.parts:
            raise ValueError("Each scope must be relative and inside the project.")
        if any(p.is_relative_to(scope) or scope.is_relative_to(p) for p in selected):
            raise ValueError("Select distinct, non-overlapping scopes.")
        for part in (*reversed(scope.parents), scope):
            info = (root / part).lstat()
            if excluded(info, device):
                raise ValueError(f"Unsupported scope or ancestor: {part}")
            if stat.S_ISDIR(info.st_mode):
                remember(directories, root / part, info)
        # A short Windows name can otherwise hide .git or repeat an earlier scope.
        physical = root / scope
        if os.name == "nt" and physical.resolve(strict=True) != physical:
            raise ValueError("Use the original directory and file names without aliases.")
        selected[scope] = info
    if len(selected) > 1:
        check_scope_identities(root, selected, directories)
    return root, device, selected, directories


def stamp(info):
    # Windows can return different ctime values for the path and the open handle.
    extra = info.st_birthtime_ns if os.name == "nt" else info.st_ctime_ns
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, extra


class Changed(OSError):
    """A path or its file changed while being observed."""

    def __init__(self):
        super().__init__("A path or its file changed during the scan.")


def remember(directories, path, info):
    if directories.setdefault(path, identity(info)) != identity(info):
        raise Changed


def check_parents(path, directories):
    for parent in reversed(path.parents):
        info = parent.lstat()
        if (excluded(info, info.st_dev) or not stat.S_ISDIR(info.st_mode)
                or directories.get(parent) != identity(info)):
            raise Changed


def check_file(info, expected):
    if (not stat.S_ISREG(info.st_mode) or excluded(info, expected[0])
            or stamp(info) != expected):
        raise Changed


def fingerprint(path, expected):
    """Bound reads by the planned length and check for growth using the open handle."""
    check_file(path.lstat(), expected)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    digest = hashlib.sha256()
    with os.fdopen(os.open(path, flags | getattr(os, "O_NONBLOCK", 0)), "rb", buffering=0) as f:
        check_file(os.fstat(f.fileno()), expected)
        remaining = expected[2]
        while remaining:
            chunk = f.read(min(remaining, 1024 * 1024))
            if not chunk:
                raise Changed
            digest.update(chunk)
            remaining -= len(chunk)
        check_file(os.fstat(f.fileno()), expected)
    check_file(path.lstat(), expected)
    return digest.hexdigest()


class Notices:
    def __init__(self, limit):
        self.limit = limit
        self.counts = Counter()
        self.examples = []

    def add(self, path, reason):
        self.counts[reason] += 1
        if len(self.examples) < self.limit:
            self.examples.append({"path": path.as_posix(), "reason": reason})

    def report(self):
        return {"counts": self.counts, "examples": self.examples}


def walk(root, device, scope, initial, directories, skipped, errors):
    """Recheck queued directories and use lstat for file identity on Windows."""
    pending = [(scope, initial)]
    while pending:
        path, expected = pending.pop()
        try:
            check_parents(root / path, directories)
            info = (root / path).lstat()
            if excluded(info, device) or not os.path.samestat(info, expected):
                raise Changed
            if stat.S_ISREG(info.st_mode):
                yield path, info
                continue
            with os.scandir(root / path) as entries:
                names = sorted(entry.name for entry in entries)
            files, children = [], []
            for name in names:
                child = path / name
                if git_entry(name):
                    skipped.add(child, "git_metadata")
                    continue
                try:
                    entry = (root / child).lstat()
                    reason = excluded(entry, device)
                    if reason:
                        skipped.add(child, reason)
                    elif stat.S_ISDIR(entry.st_mode):
                        children.append((child, entry))
                    else:
                        files.append((child, entry))
                except OSError as error:
                    errors.add(child, type(error).__name__)
            check_parents(root / path, directories)
            current = (root / path).lstat()
            if excluded(current, device) or not os.path.samestat(info, current):
                raise Changed
            for child, entry in children:
                remember(directories, root / child, entry)
            pending.extend(reversed(children))
            yield from files
        except OSError as error:
            errors.add(path, type(error).__name__)


def estimate(size_counts):
    """Count every distinct file with a nonempty size peer, even if no bytes match."""
    candidates = total = 0
    for size, count in size_counts:
        if size and count > 1:
            candidates += count
            total += size * count
    return {"candidate_files": candidates, "estimated_bytes": total}


def compare(root, sizes, directories, errors, top):
    candidates = hashed = read_bytes = repeated = 0
    groups = []
    for size, members in sizes.items():
        if len(members) < 2:
            continue
        candidates += len(members)
        matches = defaultdict(list)
        for path, expected in members:
            try:
                check_parents(root / path, directories)
                digest = fingerprint(root / path, expected)
            except OSError as error:
                errors.add(path, type(error).__name__)
                continue
            hashed += 1
            read_bytes += size
            matches[digest].append((path, expected))
        for digest, copies in matches.items():
            if len(copies) < 2:
                continue
            # A previous member may have changed while reading its peers.
            paths = []
            for path, expected in copies:
                try:
                    check_parents(root / path, directories)
                    check_file((root / path).lstat(), expected)
                    paths.append(path.as_posix())
                except OSError as error:
                    errors.add(path, type(error).__name__)
            if len(paths) > 1:
                extra = (len(paths) - 1) * size
                repeated += extra
                groups.append({"sha256": digest, "file_count": len(paths), "bytes_each": size,
                               "repeated_bytes": extra, "paths": sorted(paths)[:max(2, top)]})
    groups.sort(key=lambda item: (-item["repeated_bytes"], item["sha256"]))
    return {"candidate_files": candidates, "hashed_files": hashed, "hashed_bytes": read_bytes,
            "group_count": len(groups), "repeated_bytes": repeated, "groups": groups[:top]}


def bucket():
    return {"paths": 0, "path_bytes": 0}


def ranking(buckets, key, top):
    names = heapq.nsmallest(top, buckets, key=lambda name: (-buckets[name]["path_bytes"], name))
    return {"count": len(buckets), "items": [{key: name, **buckets[name]} for name in names]}


def inventory(project_root, scopes, *, duplicates=False, top=10, max_hash_bytes=None):
    if top < 1 or not scopes or any(not str(s).strip() for s in scopes):
        raise ValueError("Provide at least one explicit scope and a positive result limit.")
    if max_hash_bytes is not None and (
            not duplicates or type(max_hash_bytes) is not int or max_hash_bytes < 0):
        raise ValueError("--max-hash-bytes requires --duplicates and a nonnegative integer.")
    started = now()
    root, device, selected, directories = selected_paths(project_root, [Path(s) for s in scopes])
    skipped, errors = Notices(top), Notices(top)
    by_scope, folders, suffixes = (defaultdict(bucket) for _ in range(3))
    largest, sizes, seen = [], defaultdict(list), {}
    totals = dict(bucket(), empty_paths=0, identified_files=0, identified_bytes=0,
                  hardlink_aliases=0, unidentified_paths=0)
    for scope, initial in selected.items():
        summary = by_scope[scope.as_posix()]
        # A hard link may belong to several scopes but counts once in their union.
        local_sizes = {} if len(selected) > 1 else None
        for path, info in walk(root, device, scope, initial, directories, skipped, errors):
            size = info.st_size
            # Direct files share a row. Each immediate child directory owns its subtree.
            parts = path.relative_to(scope).parts
            folder = (scope / parts[0]) if len(parts) > 1 else path.parent
            for row in (totals, summary, folders[folder.as_posix()], suffixes[path.suffix.lower()]):
                row["paths"] += 1
                row["path_bytes"] += size
            totals["empty_paths"] += int(size == 0)
            name = path.as_posix()
            heapq.heappush(largest, (size, name))
            if len(largest) > top:
                heapq.heappop(largest)
            if not info.st_ino:
                totals["unidentified_paths"] += 1
                errors.add(path, "unknown_file_identity")
                continue
            key = identity(info)
            if local_sizes is not None:
                local_sizes.setdefault(key, size)
            if key in seen:
                totals["hardlink_aliases"] += 1
                if seen[key] != stamp(info):
                    errors.add(path, "Changed")
                continue
            # An additional hard link may appear after the first observation.
            seen[key] = stamp(info)
            totals["identified_files"] += 1
            totals["identified_bytes"] += size
            if duplicates and size:
                sizes[size].append((path, seen[key]))
        if local_sizes is not None:
            summary["standalone_estimate"] = estimate(Counter(local_sizes.values()).items())
            del local_sizes
    if duplicates:
        plan = estimate((size, len(members)) for size, members in sizes.items())
    else:
        plan = estimate(Counter(version[2] for version in seen.values()).items())
    del seen
    over_limit = max_hash_bytes is not None and plan["estimated_bytes"] > max_hash_bytes
    plan.update(max_hash_bytes=max_hash_bytes, over_limit=over_limit)
    matches = None
    if duplicates and not over_limit:
        matches = compare(root, sizes, directories, errors, top)
    return {
        "status": "partial" if errors.counts or over_limit else "ok",
        "project_root": str(project_root), "started_at": started, "finished_at": now(),
        "measurement": "logical_bytes", "top": top, "scopes": by_scope, "totals": totals,
        "folders": ranking(folders, "path", top), "extensions": ranking(suffixes, "extension", top),
        "largest_paths": [{"path": name, "bytes": size} for size, name in sorted(largest, reverse=True)],
        "duplicate_plan": plan, "duplicates": matches,
        "skipped": skipped.report(), "errors": errors.report(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project-root", required=True, help="Absolute local project directory")
    parser.add_argument("--scope", action="append", required=True,
                        help="Relative directory or file. Repeat for disjoint selections. Use . for the tree.")
    parser.add_argument("--duplicates", action="store_true",
                        help="Hash nonempty files with size peers to compare content")
    parser.add_argument("--max-hash-bytes", type=int,
                        help="With --duplicates, skip all content reads if the estimate exceeds this many bytes")
    parser.add_argument("--top", type=int, default=10, help="Limit displayed rows and examples, not reads")
    args = parser.parse_args(argv)
    try:
        result = inventory(args.project_root, args.scope, duplicates=args.duplicates, top=args.top,
                           max_hash_bytes=args.max_hash_bytes)
    except (OSError, ValueError) as error:
        result = {"status": "error", "reason": type(error).__name__, "message": str(error)}
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
