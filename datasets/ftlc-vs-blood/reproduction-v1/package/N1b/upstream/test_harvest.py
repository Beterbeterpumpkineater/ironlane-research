"""Collection contracts exercised with real HTTP, SQLite, process interruption, CLI, and MCP."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import threading
import tracemalloc
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

import pytest
from filelock import FileLock

from magic_scraper.discovery import discover
from magic_scraper.harvest import HarvestRequest, harvest
from magic_scraper.models import ApiOperation, DiscoveryRequest
from magic_scraper.recipes import CollectionRecipe, compile_operation, initial_plan


@pytest.fixture
def api():
    state = dict(
        total=2507,
        hits=[],
        fail=False,
        changed=False,
        pause=True,
        large=False,
        entered=threading.Event(),
        release=threading.Event(),
    )

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            p = urlsplit(self.path)
            q = dict(parse_qsl(p.query))
            state["hits"].append(self.path)
            headers = {}
            if p.path == "/robots.txt":
                return self.send_body(b"User-agent: *\nDisallow: /private", "text/plain")
            if p.path == "/":
                return self.send_body(
                    b'<html><script>fetch("/offset?offset=0&limit=300&category=a")</script></html>',
                    "text/html",
                )
            if p.path in ("/sitemap.xml", "/openapi.json"):
                return self.send_body(b"", "text/plain", 404)
            if p.path == "/rate":
                return self.send_body(b"{}", headers={"Retry-After": "30"}, status=429)
            if p.path == "/bad-json":
                return self.send_body(b'{"data":[{"id":1,"id":2}]}')
            if p.path == "/error":
                return self.send_body(b'{"errors":[{"message":"No access"}],"data":[{"id":1}]}')
            if p.path == "/outside":
                return self.send_body(b'{"data":[{"id":1}],"next":"http://127.0.0.1:1/other"}')
            if p.path == "/ambiguous":
                return self.send_body(b'{"items":[{"id":1}],"results":[{"id":2}]}')
            total = state["total"]
            limit = int(q.get("limit", 200))
            offset = int(q.get("offset", 0))
            if p.path in ("/page", "/metadata-page", "/array-envelope"):
                offset = (int(q.get("page", 1)) - 1) * limit
            if p.path in ("/cursor", "/repeat"):
                offset = int(q.get("cursor", "c0")[1:])
            if p.path == "/pause" and offset == 200 and state["pause"]:
                state["pause"] = False
                state["entered"].set()
                state["release"].wait(15)
            if state["fail"] and offset == 300:
                return self.send_body(b"{}", status=503)
            if p.path == "/repeat":
                offset = 0
            rows = [
                {
                    "id": i,
                    "name": ("changed" if state["changed"] and i == 0 else f"row-{i}"),
                    "category": q.get("category", "a"),
                    "value": 0,
                    **({"payload": "x" * 2048} if state["large"] else {}),
                }
                for i in range(offset, min(offset + limit, total))
            ]
            if p.path == "/missing" and rows:
                rows[-1]["name"] = None
            if p.path in ("/empty-array", "/empty-object") and rows:
                rows[-1]["name"] = [] if p.path == "/empty-array" else {}
            if p.path == "/conflict" and offset:
                rows[0]["id"] = 0
            if p.path == "/duplicates" and offset and rows:
                rows.insert(0, {"id": 0, "name": "row-0", "category": q.get("category", "a"), "value": 0})
            body = {"data": rows, "total": total, "snapshot": "fixed-1"}
            if p.path == "/metadata-page":
                body["page"] = int(q.get("page", 1))
            if p.path == "/no-ids":
                body["data"] = [{"value": "identical"} for _ in rows]
            if p.path == "/total-change" and offset:
                body["total"] += 1
            if p.path == "/snapshot-change" and offset:
                body["snapshot"] = "fixed-2"
            next_offset = offset + limit
            pairs = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k != "offset"]
            nxt = (
                p.path + "?" + urlencode(pairs + [("offset", str(next_offset))])
                if next_offset < total
                else None
            )
            if p.path in ("/next", "/duplicates", "/bad-filter", "/short", "/cycle"):
                body["next"] = nxt
                if p.path == "/short":
                    body["next"] = None
                if p.path == "/bad-filter":
                    body["next"] = "/bad-filter?offset=200"
                if p.path == "/cycle":
                    body["next"] = "/cycle" if offset else "/cycle?offset=200"
            elif p.path in ("/cursor", "/repeat"):
                body["next_cursor"] = f"c{next_offset}" if next_offset < total else None
            elif p.path == "/links":
                if nxt:
                    headers["Link"] = f'<{nxt}>; rel="next"'
            if p.path == "/unknown":
                body["has_more"] = True
            if p.path in ("/unbounded", "/scalar"):
                body = {"data": rows}
            if p.path == "/scalar":
                body = list(range(offset, min(offset + limit, total)))
            if p.path == "/private":
                body = {"data": rows}
            if p.path == "/array-envelope":
                body = [{"page": int(q.get("page", 1)), "total": total, "per_page": limit}, rows]
            return self.send_body(json.dumps(body).encode(), headers=headers)

        def send_body(self, body, content_type="application/json", status=200, headers=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}", state
    state["release"].set()
    httpd.shutdown()
    httpd.server_close()
    thread.join()


def request(url, *, recipe=None, **kw):
    return HarvestRequest(
        recipe=CollectionRecipe(url=url, **(recipe or {})),
        allow_private=True,
        respect_robots=False,
        delay=0,
        timeout=2,
        **kw,
    )


def records(result):
    return [
        json.loads(line) for line in Path(result["artifacts"]["dataset"]["path"]).read_text().splitlines()
    ]


@pytest.mark.parametrize(
    "route",
    [
        "/offset?offset=900&limit=300",
        "/page?page=3&limit=300",
        "/next",
        "/links",
        "/cursor",
        "/cursor?cursor=c600",
        "/metadata-page",
        "/array-envelope",
    ],
)
async def test_complete_all_records_with_inferred_pagination(api, tmp_path, route):
    base, state = api
    r = await harvest(request(base + route), tmp_path / "job")
    assert r["status"] == "complete", r
    assert r["records"] == state["total"] > 2000
    assert [row["id"] for row in records(r)] == list(range(state["total"]))
    assert r["coverage"] == "expected_count_matched"
    assert r["snapshot_consistency"] == "unverified"
    data = Path(r["artifacts"]["dataset"]["path"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == r["artifacts"]["dataset"]["sha256"]


async def test_resume_page_checkpoint_and_preserve_filters(api, tmp_path):
    base, state = api
    url = base + "/offset?offset=0&limit=300&category=z&tag=x&tag=y"
    first = await harvest(request(url, max_pages=2), tmp_path)
    assert first["status"] == "partial" and first["records"] == 600
    second = await harvest(request(url), tmp_path)
    assert second["status"] == "complete" and second["resume_anchor_checks"] == 1
    assert len(records(second)) == 2507
    assert all(row["category"] == "z" for row in records(second))
    assert all("category=z" in h and "tag=x&tag=y" in h for h in state["hits"])
    hits = len(state["hits"])
    again = await harvest(request(url), tmp_path)
    assert again["metrics"]["requests"] == 0 and len(state["hits"]) == hits


async def test_transient_failed_page_remains_pending_and_recovers(api, tmp_path):
    base, state = api
    state["fail"] = True
    r = await harvest(request(base + "/offset?offset=0&limit=300"), tmp_path)
    assert r["status"] == "partial" and r["records"] == 300
    assert "offset=300" in r["next_url"]
    state["fail"] = False
    # Backoff is deliberately persisted; expire the local fixture's short retry deadline.
    db = sqlite3.connect(tmp_path / "job.sqlite3")
    row = json.loads(db.execute("SELECT value FROM meta WHERE key='state'").fetchone()[0])
    row["retry_after_at"] = 0
    with db:
        db.execute("UPDATE meta SET value=? WHERE key='state'", (json.dumps(row),))
    db.close()
    r = await harvest(request(base + "/offset?offset=0&limit=300"), tmp_path)
    assert r["status"] == "complete" and len(records(r)) == state["total"]


async def test_retry_after_persists_without_another_request(api, tmp_path):
    base, state = api
    r = await harvest(request(base + "/rate"), tmp_path)
    assert r["status"] == "partial"
    hits = len(state["hits"])
    r = await harvest(request(base + "/rate"), tmp_path)
    assert r["reason"] == "retry_after_not_elapsed" and len(state["hits"]) == hits


@pytest.mark.parametrize(
    "route,reason",
    [
        ("/repeat", "pagination_no_new_records"),
        ("/cycle", "pagination_url_loop"),
        ("/total-change?offset=0", "source_total_changed"),
        ("/conflict?offset=0", "record_changed_between_pages"),
        ("/bad-filter?category=a", "continuation_changed_filters"),
        ("/outside", "continuation_out_of_scope"),
        ("/bad-json", "invalid_json_response"),
        ("/error", "api_error_envelope"),
        ("/ambiguous", "ambiguous_or_missing_record_array"),
        ("/unknown", "more_records_reported_but_pagination_unknown"),
    ],
)
async def test_bad_source_never_reports_complete(api, tmp_path, route, reason):
    base, _ = api
    r = await harvest(request(base + route), tmp_path)
    assert r["status"] == "failed" and reason in r["reason"], r


async def test_count_mismatch_is_incomplete_with_full_available_artifact(api, tmp_path):
    base, _ = api
    r = await harvest(request(base + "/short"), tmp_path)
    assert r["status"] == "incomplete" and r["records"] == 200
    assert r["reason"] == "record_count_mismatch" and len(records(r)) == 200


async def test_explicit_expected_count_cannot_hide_larger_source(api, tmp_path):
    base, _ = api
    r = await harvest(request(base + "/offset?offset=0", recipe={"expected_count": 200}), tmp_path)
    assert r["status"] == "failed" and r["reason"] == "expected_count_disagrees_with_source_total"


async def test_source_anchor_changes_prevent_mixed_resume(api, tmp_path):
    base, state = api
    url = base + "/offset?offset=0&limit=300"
    await harvest(request(url, max_pages=1), tmp_path)
    state["changed"] = True
    r = await harvest(request(url), tmp_path)
    assert r["status"] == "failed" and r["reason"] == "source_anchor_changed_since_checkpoint"
    assert r["records"] == 300 and records(r)[0]["name"] == "row-0"


async def test_snapshot_marker_change_stops_collection(api, tmp_path):
    base, _ = api
    r = await harvest(
        request(base + "/snapshot-change?offset=0", recipe={"snapshot_path": "/snapshot"}), tmp_path
    )
    assert r["status"] == "failed" and r["reason"] == "snapshot_marker_changed"
    assert r["snapshot_consistency"] == "source_changed"


async def test_identical_records_without_ids_are_preserved(api, tmp_path):
    base, state = api
    r = await harvest(request(base + "/no-ids?limit=3000"), tmp_path)
    assert r["status"] == "complete" and r["records"] == state["total"]
    assert len(records(r)) == state["total"] and r["duplicates"] == 0
    assert r["deduplication"] == "page_position_identical_values_preserved"


async def test_repeated_pages_without_ids_are_reported_as_ambiguous(api, tmp_path):
    base, _ = api
    r = await harvest(request(base + "/no-ids?offset=0&limit=200"), tmp_path)
    assert r["status"] == "failed" and r["records"] == 200
    assert r["reason"] == "repeated_page_without_stable_record_keys"


async def test_identical_duplicates_are_reconciled(api, tmp_path):
    base, _ = api
    r = await harvest(request(base + "/duplicates"), tmp_path)
    assert r["status"] == "complete" and r["records"] == 2507 and r["duplicates"] > 0
    assert len({row["id"] for row in records(r)}) == 2507


@pytest.mark.parametrize("route", ["/missing", "/empty-array", "/empty-object"])
async def test_required_fields_and_zero_values(api, tmp_path, route):
    base, _ = api
    r = await harvest(request(base + route, recipe={"required_fields": ["/name"]}), tmp_path / "missing")
    assert r["status"] == "failed" and r["records"] == 0 and "required_field_missing" in r["reason"]
    r = await harvest(
        request(base + "/offset?offset=0", recipe={"required_fields": ["/value"]}), tmp_path / "zero"
    )
    assert r["status"] == "complete"


async def test_record_budget_never_advances_over_unsaved_rows(api, tmp_path):
    base, _ = api
    url = base + "/offset?offset=0&limit=300"
    r = await harvest(request(url, max_records=350), tmp_path)
    assert r["records"] == 300 and r["reason"] == "record_budget_exhausted" and "offset=300" in r["next_url"]
    r = await harvest(request(url), tmp_path)
    assert r["status"] == "complete" and r["records"] == 2507


async def test_transaction_rolls_back_entire_page_and_cursor(api, tmp_path):
    base, _ = api
    url = base + "/offset?offset=0&limit=200"
    await harvest(request(url, max_pages=1), tmp_path)
    with sqlite3.connect(tmp_path / "job.sqlite3") as db:
        db.execute(
            "CREATE TRIGGER fail_page BEFORE INSERT ON records WHEN NEW.ordinal=250 BEGIN SELECT RAISE(ABORT, 'fixture'); END"
        )
    r = await harvest(request(url), tmp_path)
    assert r["status"] == "failed" and r["records"] == 200 and r["pages"] == 1
    assert "offset=200" in r["next_url"] and len(records(r)) == 200
    with sqlite3.connect(tmp_path / "job.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM records").fetchone()[0] == 200
        db.execute("DROP TRIGGER fail_page")
    r = await harvest(request(url, retry_failed=True), tmp_path)
    assert r["status"] == "complete" and r["records"] == 2507


async def test_changed_recipe_and_unknown_outputs_are_not_overwritten(api, tmp_path):
    base, _ = api
    await harvest(request(base + "/offset?offset=0", max_pages=1), tmp_path / "job")
    with pytest.raises(ValueError, match="Recipe changed"):
        await harvest(request(base + "/offset?offset=0&category=different"), tmp_path / "job")
    other = tmp_path / "other"
    other.mkdir()
    (other / "records.jsonl").write_text("my file")
    with pytest.raises(ValueError, match="empty job directory"):
        await harvest(request(base + "/offset?offset=0"), other)
    assert (other / "records.jsonl").read_text() == "my file"


async def test_single_writer_lock(api, tmp_path):
    base, state = api
    with FileLock(tmp_path / "job.lock"):
        r = await harvest(request(base + "/offset?offset=0"), tmp_path)
    assert r["status"] == "busy" and not state["hits"]


async def test_existing_unrelated_database_is_untouched(api, tmp_path):
    base, _ = api
    with sqlite3.connect(tmp_path / "job.sqlite3") as db:
        db.execute("CREATE TABLE user_data(value TEXT)")
        db.execute("INSERT INTO user_data VALUES ('preserve')")
    before = (tmp_path / "job.sqlite3").read_bytes()
    with pytest.raises(ValueError, match="no recognized collection job"):
        await harvest(request(base + "/offset?offset=0"), tmp_path)
    assert (tmp_path / "job.sqlite3").read_bytes() == before


async def test_scopes_robots_and_response_cap(api, tmp_path):
    base, _ = api
    r = await harvest(HarvestRequest(recipe=CollectionRecipe(url=base + "/offset")), tmp_path / "scope")
    assert r["status"] == "failed" and "private" in r["reason"]
    r = await harvest(
        HarvestRequest(recipe=CollectionRecipe(url=base + "/private"), allow_private=True),
        tmp_path / "robots",
    )
    assert r["status"] == "failed" and "robots" in r["reason"]
    r = await harvest(request(base + "/offset?offset=0", max_response_bytes=1024), tmp_path / "cap")
    assert r["status"] == "partial" and r["reason"] == "fetch:truncated" and r["records"] == 0


async def test_discovered_api_compiles_and_collects_via_cli(api, tmp_path):
    base, _ = api
    report = await discover(DiscoveryRequest(url=base, allow_private=True, respect_robots=False, delay=0))
    operation = next(op for op in report["api_catalog"] if "/offset?" in op["url"])
    catalog = tmp_path / "api-catalog.json"
    catalog.write_text(json.dumps([operation]))
    recipe = tmp_path / "recipe.json"
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "magic_scraper",
            "compile-api",
            str(catalog),
            "--operation",
            operation["id"],
            "--out",
            str(recipe),
        ],
        capture_output=True,
        text=True,
    )
    assert p.returncode == 0, p.stderr
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "magic_scraper",
            "harvest",
            "--recipe",
            str(recipe),
            "--out",
            str(tmp_path / "job"),
            "--allow-private",
            "--ignore-robots",
            "--delay",
            "0",
        ],
        capture_output=True,
        text=True,
    )
    assert p.returncode == 0, p.stdout + p.stderr
    r = json.loads(p.stdout)
    assert r["records"] == 2507 and r["recipe"]["source_operation_id"] == operation["id"]


async def test_killed_process_resumes_committed_page(api, tmp_path):
    base, state = api
    url = base + "/pause?offset=0&limit=200"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "magic_scraper",
            "harvest",
            url,
            "--out",
            str(tmp_path),
            "--allow-private",
            "--ignore-robots",
            "--delay",
            "0",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert state["entered"].wait(10), proc.poll()
        with sqlite3.connect(tmp_path / "job.sqlite3") as db:
            assert db.execute("SELECT count(*) FROM records").fetchone()[0] == 200
        proc.kill()
        proc.communicate(timeout=5)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate(timeout=5)
        state["release"].set()
    r = await harvest(request(url), tmp_path)
    assert r["status"] == "complete" and r["records"] == 2507 and r["resume_anchor_checks"] == 1
    assert [row["id"] for row in records(r)] == list(range(2507))


async def test_dataset_memory_does_not_grow_with_all_records(api, tmp_path, record_property):
    base, state = api
    state.update(total=30_000, large=True)
    tracemalloc.start()
    try:
        r = await harvest(request(base + "/offset?offset=0&limit=100"), tmp_path)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert r["status"] == "complete" and r["records"] == 30_000
    assert r["artifacts"]["dataset"]["bytes"] > 60_000_000
    assert peak < 16 * 1024**2, peak
    record_property("harvest_peak_python_bytes", peak)
    record_property("harvest_export_bytes", r["artifacts"]["dataset"]["bytes"])


async def test_private_state_and_public_report_redaction(api, tmp_path):
    base, _ = api
    r = await harvest(request(base + "/offset?offset=0&token=example-secret-value"), tmp_path)
    assert "example-secret-value" not in json.dumps(r)
    assert "example-secret-value" not in (tmp_path / "job.json").read_text()
    assert os.stat(tmp_path / "job.sqlite3").st_mode & 0o077 == 0


@pytest.mark.parametrize(
    "operation",
    [
        ApiOperation(id="a", url="https://example.com/data", method="POST"),
        ApiOperation(id="a", url="https://example.com/data", unresolved=True),
        ApiOperation(id="a", url="https://example.com/data", response_kind="application_state"),
    ],
)
def test_compiler_rejects_unusable_operations(operation):
    with pytest.raises(ValueError):
        compile_operation(operation)


@pytest.mark.parametrize("query", ["start=2020-01-01&end=2026-01-01", "page=overview", "start=2020"])
def test_inference_does_not_rewrite_ambiguous_business_filters(query):
    url = "https://example.com/data?" + query
    plan = initial_plan(CollectionRecipe(url=url))
    assert plan["url"] == url and plan["pagination"] == "auto"
