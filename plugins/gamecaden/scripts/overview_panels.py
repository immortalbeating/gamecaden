"""Manage prepared loopback panels without a separate daemon or a PID registry."""
from __future__ import annotations

from dataclasses import dataclass
import http.client
import json
from pathlib import Path
import re
import sys
import time

import review_entry
from overview_actions import ActionError, bounded_bytes, checked, loopback_port_available, project_path
from workflow_formats import WorkflowError, json_load


def current_review(rows):
    marked = [row for row in rows if row.get("current")]
    checked(len(marked) <= 1, "Mark just one current review target.", "ambiguous_review")
    return marked[0] if marked else None


class ReviewHeartbeat:
    """The overview owns one renewable heartbeat. Other rounds retain their own idle timers."""

    def __init__(self):
        self.due = 0
        self.current = None
        self.error = None

    def update(self, session):
        entry = session.entry
        entry.check_revision()
        actions = session.actions
        row = current_review(actions.targets["review"])
        if row is None:
            self.due = float("inf")
            return
        # Recheck the selected manifest and bound report, never inventory other rounds.
        path, sha, _ = actions.review_path(row)
        config, _, _ = review_entry.read_config(path, sha)
        checked(type(config["idleSeconds"]) is int and config["idleSeconds"] > 0,
                "The review idle timeout is invalid.")
        checked(config["port"] != entry.port, "The current review and overview need distinct ports.",
                "port_conflict")
        endpoint = Endpoint.review(entry, row)
        state = endpoint.request()["state"]
        entry.check_revision()
        if state == "stopped":
            review_entry.ensure_entry(path, python=sys.executable, expected_config=sha)
            state = endpoint.request()["state"]
        checked(state == "running" and review_entry.health(config, sha),
                "Review unavailable. Check the port and restart only the matching outdated review service.",
                "review_unavailable")
        self.current = {"id": row["id"], "port": config["port"]}
        self.due = time.monotonic() + min(60, config["idleSeconds"] / 3)
        self.error = None


@dataclass(frozen=True)
class Endpoint:
    port: int
    key: str

    @classmethod
    def overview(cls, entry):
        return cls(entry.port, review_entry.panel_key("overview", entry.root, entry.path, entry.toolkit))

    @classmethod
    def review(cls, entry, row):
        path = project_path(entry.root, row["entry"])
        file = project_path(entry.root, row["entry"] + "/" + review_entry.CONFIG)
        config = json_load(bounded_bytes(file, 65536).decode("utf-8"))
        checked(Path(config["root"]) == entry.root and Path(config["entry"]) == path
                and type(config["port"]) is int and 1024 <= config["port"] <= 65535
                and (not entry.pinned or config.get("toolkit") == entry.toolkit),
                "The registered review binding is invalid.")
        return cls(config["port"], review_entry.panel_key("review", entry.root, path, config.get("toolkit")))

    def request(self, action="status", instance=None, identity=None):
        # Never use the browser heartbeat here. Inspecting a round must not extend its lifetime.
        if action == "status" and loopback_port_available(self.port):
            return {"state": "stopped"}
        headers = {"X-Gamecaden-Entry": self.key}
        if instance:
            headers["X-Gamecaden-Instance"] = instance
        if identity:
            headers["X-Gamecaden-Config"] = identity
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=12 if action == "start" else 1)
        try:
            conn.request("GAMECADEN", "/" + action, headers=headers)
            response = conn.getresponse()
            data = json.loads(response.read(8192)) if response.status == 200 else None
            if (isinstance(data, dict) and data.get("entry") == self.key
                    and re.fullmatch("[a-f0-9]{48}", str(data.get("instance", "")))
                    and (instance is None or data["instance"] == instance)):
                return {**data, "state": "stopping" if data.get("stopping") else "running"}
        except ConnectionRefusedError:
            return {"state": "stopped"}
        except (OSError, http.client.HTTPException, ValueError):
            pass
        finally:
            conn.close()
        return {"state": "unavailable"}

    def activate(self, identity):
        info = self.request()
        checked(info["state"] == "running", "The overview cannot be managed. Check the running version.")
        result = self.request("start", info["instance"], identity)
        checked(result.get("keepRunning") is True and result["state"] == "running",
                "The overview changed before activation. Reopen the prepared entry.")
        return {key: result.get(key) for key in ("keepRunning", "currentReview", "reviewError")}

    def inspect(self, stop):
        data = self.request()
        if stop and data["state"] == "running":
            data = self.request("stop", data["instance"])
        if stop and data["state"] == "stopping":
            deadline = time.monotonic() + 12
            while data["state"] == "stopping" and time.monotonic() < deadline:
                time.sleep(.1)
                data = self.request()
        return {"port": self.port, **{key: data[key] for key in
                ("state", "keepRunning", "currentReview", "reviewError") if key in data}}


def inspect_panels(entry, *, stop=False):
    """Stop the owner first, then only services registered to this exact project."""
    overview = Endpoint.overview(entry).inspect(stop)
    if stop:
        checked(overview["state"] == "stopped", "The overview could not be safely stopped.", "stop_failed")
    rows = {}
    for row in entry.targets()["review"]:
        if row["entry"] not in rows or row.get("current"):
            rows[row["entry"]] = row
    reviews = []
    for row in rows.values():
        try:
            info = Endpoint.review(entry, row).inspect(stop)
        except (ActionError, WorkflowError, OSError, ValueError, KeyError, TypeError) as exc:
            info = {"state": "unavailable", "error": str(exc)}
        reviews.append({"id": row["id"], "current": row.get("current", False), **info})
    return {"overview": overview, "reviews": reviews}
