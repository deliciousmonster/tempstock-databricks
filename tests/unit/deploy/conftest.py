"""A fake workspace behind the `databricks` CLI, and a Ctx wired to it; no process is spawned."""

from __future__ import annotations

import gzip
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.unit.fakes import FakeStore
from weather_signal import config
from weather_signal.agent import launchd
from weather_signal.deploy import genie, phases, reader, scope, wheel
from weather_signal.deploy.cli import Result
from weather_signal.deploy.context import Ctx

REPO = Path(__file__).parents[3]
WRITES = (
    ("bundle", "deploy"),
    ("bundle", "run"),
    ("bundle", "destroy"),
    ("jobs", "update"),
    ("service-principals", "create"),
    ("secrets", "put-secret"),
    ("genie", "create-space"),
    ("genie", "update-space"),
    ("genie", "trash-space"),
    ("service-principal-secrets-proxy", "create"),
    ("service-principal-secrets-proxy", "delete"),
    ("-m", "weather_signal.agent"),
    ("repos", "create"),
    ("repos", "update"),
    ("workspace", "delete"),
    ("workspace", "update-permissions"),
    ("grants", "update"),
    ("permissions", "update"),
    ("-i",),  # `security -i`: a keychain write, its command on stdin
)
HEAD = "c0ffee" * 6 + "c0ff"
# The Git folder as `repos get` returns it, on main at the remote's head.
FOLDER = {
    "object_type": "REPO", "id": 77, "url": config.GIT_FOLDER_URL,
    "branch": config.GIT_FOLDER_BRANCH, "head_commit_id": HEAD,
}  # fmt: skip
# dev's space as get-space returns it: the repo's serialized space, key for key (measured).
SPACE = {
    "space_id": "g-1",
    "title": "dev_weather-signal",
    "description": genie.DESCRIPTION,
    "serialized_space": genie.serialized(REPO, "workspace.dev_app"),
}
HOST = "https://example.cloud.databricks.com"
FAKE_SECRET = "fake-secret-value-0001"
KEYCHAIN_SECRET = "reader-secret-in-keychain-0002"


APP = "/.bundle/weather-signal/dev/files/app"
PRINCIPALS = (
    {"displayName": "weather-signal-runner", "applicationId": "r-1", "id": "11"},
    {"displayName": "weather-signal-agent", "applicationId": "a-1", "id": "12"},
    {"displayName": "weather-signal-reader", "applicationId": "rd-1", "id": "13"},
)


def _level(level: str, inherited: bool = False) -> dict[str, Any]:
    return {"permission_level": level, "inherited": inherited}


def app_acl() -> list[dict[str, Any]]:
    """dev's files/app ACL as get-permissions answers it, the agent's read already granted."""
    return [
        {"user_name": "owner@example.com", "all_permissions": [_level("CAN_MANAGE", True)]},
        {"service_principal_name": "a-1", "all_permissions": [_level("CAN_READ")]},
    ]


def ok(doc: Any) -> Result:
    return Result(0, json.dumps(doc), "")


class Workspace:
    """Every probe answers from these fields; a key in `broken` answers exit 1 with no text."""

    # Never mutated, only rebound by a test or a grant; None: the folder is absent.
    app_acl: Sequence[dict[str, Any]] | None = tuple(app_acl())

    def __init__(self) -> None:
        self.principals = [dict(sp) for sp in PRINCIPALS]
        self._reader_world()
        self.schemas = ["dev_raw", "dev_daily", "dev_signals", "dev_ops"]
        self.secrets = [{"key": config.SECRET_KEY}]
        self.plan: dict[str, Any] = {
            "plan_version": 2,
            "plan": {"resources.jobs.score": {"action": "skip"}},
        }
        self.tables = {
            s: sorted(t for sch, t in phases.pipeline_tables(REPO) if sch == s)
            for s in ("raw", "daily", "signals")
        }
        self.app: dict[str, Any] | None = {
            "name": "dev-weather-signal-ui",
            "service_principal_client_id": "app-1",
            "active_deployment": {"status": {"state": "SUCCEEDED"}},
        }
        self.spaces = [dict(SPACE)]
        self.updated: list[tuple[str, dict[str, Any]]] = []
        self.created: list[dict[str, Any]] = []
        self.pending: list[dict[str, Any]] = []
        self.list_lag = 0
        self.warehouses = [{"id": "wh-1", "name": "Serverless Starter Warehouse"}]
        self.metadata: str | None = None
        self.broken: set[str] = set()
        self.calls: list[list[str]] = []
        self.stdin: list[str | None] = []
        self.rc: dict[str, Result] = {}
        self.launched = True
        self.agent_running = False
        self.gui = True  # launchctl sees gui/<uid>: false from an ssh session
        self.straggler = 0  # pgrep calls that still find an agent process after the bootout
        self.jobs: dict[str, str] = {}  # deployed job name -> its schedule's pause_status
        self.git_credentials = [{"credential_id": 1, "git_provider": "gitHubOAuth"}]
        self.remote_head: str | None = HEAD  # None: git ls-remote does not answer
        self.git_folder: dict[str, Any] | None = dict(FOLDER)  # what sits at the folder's path
        self.artifacts: dict[str, dict[str, Any]] | None = None  # path -> its listing row

    def _reader_world(self) -> None:
        # Unity Catalog grants: (type, full name) -> principal -> its direct privileges.
        self.uc_grants: dict[tuple[str, str], dict[str, set[str]]] = {}
        self.warehouse_acl = [{"service_principal_name": "rd-1", "all_permissions": [
            _level("CAN_USE")]}]  # fmt: skip
        self.keychain: dict[str, str] = {"rd-1": KEYCHAIN_SECRET}  # account -> secret
        self.keychain_refuses = False
        # What a principal inherits on a securable (from its catalog or a group), seen only as effective.
        self.uc_inherited: dict[tuple[str, str], dict[str, set[str]]] = {}
        # The agent's relay: EXECUTE direct, USE CATALOG and USE SCHEMA through the users group.
        self.uc_grants[("MODEL_PROVIDER_SERVICE", launchd.SERVICE)] = {"a-1": {"EXECUTE"}}
        self.uc_inherited[("CATALOG", "workspace")] = {"a-1": {"USE_CATALOG"}}
        self.uc_inherited[("SCHEMA", "workspace.default")] = {"a-1": {"USE_SCHEMA"}}

    def writes(self) -> list[list[str]]:
        return [c for c in self.calls if tuple(c[1:3]) in WRITES]

    def __call__(self, argv: Sequence[str], stdin: str | None = None) -> Result:
        a = list(argv)
        self.calls.append(a)
        self.stdin.append(stdin)
        verb = " ".join(a[1:3])
        if verb in self.broken:
            return Result(1, "", "")
        if verb in self.rc:
            return self.rc[verb]
        if verb == "jobs update":
            return self._update(a)
        if verb == "jobs list" and "--name" in a:
            return self._jobs(a[a.index("--name") + 1])
        if verb == "genie get-space":
            hit = [s for s in self.spaces + self.pending if s["space_id"] == a[3]]
            return ok(hit[0]) if hit else Result(1, "", "Error: Space does not exist.\n")
        if a[0] == "security":
            return self._security(a, stdin)
        if verb == "grants get-effective":
            return self._uc_effective(a)
        if verb in ("grants get", "grants update"):
            return self._uc(verb, a)
        if verb in ("permissions get", "permissions update") and a[3] == "warehouses":
            return self._warehouse(verb, a)
        if a[0] in ("launchctl", "pgrep"):
            return self._launchctl(a)
        if verb.endswith("-permissions") or (verb == "workspace get-status" and APP in a[3]):
            return self._app_folder(verb, a)
        if a[0] == "env" or verb.startswith("repos ") or verb == "workspace get-status":
            return self._git(verb, a)
        if verb == "current-user me" and a[a.index("--profile") + 1] == "weather-signal-agent":
            return self._answer("agent me", a)
        return self._answer(verb, a)

    def _genie_write(self, verb: str, a: list[str]) -> Result:
        body = json.loads(Path(a[a.index("--json") + 1].removeprefix("@")).read_text())
        if verb == "genie update-space":
            self.updated.append((a[3], body))
            for space in self.spaces + self.pending:
                if space["space_id"] == a[3]:
                    space.update(body)
            return ok({"space_id": a[3]})
        self.created.append(body)
        sid = f"g-{len(self.spaces) + 1}"
        self.pending.append(
            {"space_id": sid, **{k: body[k] for k in ("title", "description", "serialized_space")}}
        )
        return ok({"space_id": sid})

    def _git(self, verb: str, a: list[str]) -> Result:
        """git ls-remote, the path's status and the Repos API, over `git_folder`."""
        f = self.git_folder
        if a[0] == "env":
            ok_ = self.remote_head is not None
            return Result(0, f"{self.remote_head}\t{a[-1]}\n", "") if ok_ else Result(128, "", "")
        if verb == "workspace get-status":
            if f is None:
                return Result(1, "", f"Error: Path ({a[3]}) doesn't exist.\n")
            return ok({"object_type": f["object_type"], "object_id": f.get("id", 5), "path": a[3]})
        if verb == "repos create":
            self.git_folder = f = {"object_type": "REPO", "id": 78, "url": a[3], "branch": "dev"}
            f["head_commit_id"] = "old"
            return ok({"id": 78, "url": a[3], "branch": "dev"})
        if verb == "repos get" and (f is None or f.get("plain")):
            return Result(1, "", "Error: Git folder (Repo) has invalid type\n")
        if verb == "repos update" and f is not None:
            f["branch"], f["head_commit_id"] = a[a.index("--branch") + 1], self.remote_head
        return ok({k: v for k, v in (f or {}).items() if k != "object_type"})

    def _app_folder(self, verb: str, a: list[str]) -> Result:
        """dev's files/app: its status, its ACL, and a PATCH that adds or replaces one entry."""
        if self.app_acl is None:
            return Result(1, "", f"Error: Path ({a[3]}) doesn't exist.\n")
        if verb == "workspace get-status":
            return ok({"object_type": "DIRECTORY", "object_id": 9001, "path": a[3]})
        if verb == "workspace update-permissions":
            for e in json.loads(a[a.index("--json") + 1])["access_control_list"]:
                sp, level = e["service_principal_name"], _level(e["permission_level"])
                kept = [r for r in self.app_acl if r.get("service_principal_name") != sp]
                self.app_acl = [*kept, {"service_principal_name": sp, "all_permissions": [level]}]
        return ok({"object_id": f"/directories/{a[4]}", "access_control_list": self.app_acl})

    def _security(self, a: list[str], stdin: str | None) -> Result:
        """The login keychain: `-i` runs the add on stdin; a lookup prints the secret only with -w."""
        if a[1] == "-i":
            words = (stdin or "").split()
            if words[:1] == ["add-generic-password"] and not self.keychain_refuses:
                self.keychain[words[words.index("-a") + 1]] = words[words.index("-w") + 1]
            return Result(0, "", "")
        acct = a[a.index("-a") + 1]
        if acct not in self.keychain:
            return Result(
                reader.NOT_IN_KEYCHAIN, "", "security: The specified item could not be found"
            )
        return Result(0, self.keychain[acct] + "\n" if "-w" in a else 'class: "genp"\n', "")

    def _uc(self, verb: str, a: list[str]) -> Result:
        held = self.uc_grants.setdefault((a[3], a[4]), {})
        if verb == "grants update":
            for c in json.loads(a[a.index("--json") + 1])["changes"]:
                mine = held.setdefault(c["principal"], set())
                mine |= set(c.get("add", []))
                mine -= set(c.get("remove", []))
        who = a[a.index("--principal") + 1] if "--principal" in a else None
        rows = [{"principal": who_, "privileges": sorted(v)}
                for who_, v in held.items() if v and who in (None, who_)]  # fmt: skip
        return ok({"privilege_assignments": rows})

    def _uc_effective(self, a: list[str]) -> Result:
        """Direct and inherited privileges, each a {privilege} object as the CLI prints (measured)."""
        key, who = (a[3], a[4]), a[a.index("--principal") + 1]
        direct = self.uc_grants.get(key, {}).get(who, set())
        inherited = self.uc_inherited.get(key, {}).get(who, set())
        privs = [{"privilege": priv} for priv in sorted(direct)]
        privs += [
            {"privilege": priv, "inherited_from_type": "CATALOG"} for priv in sorted(inherited)
        ]
        rows = [{"principal": who, "privileges": privs}] if privs else []
        return ok({"privilege_assignments": rows})

    def _warehouse(self, verb: str, a: list[str]) -> Result:
        if verb == "permissions update":
            for e in json.loads(a[a.index("--json") + 1])["access_control_list"]:
                self.warehouse_acl = [*self.warehouse_acl, {
                    "service_principal_name": e["service_principal_name"],
                    "all_permissions": [_level(e["permission_level"])]}]  # fmt: skip
        return ok({"object_id": f"/warehouses/{a[4]}", "access_control_list": self.warehouse_acl})

    def _jobs(self, name: str) -> Result:
        st = self.jobs.get(name)
        job = {"job_id": self._id(name), "settings": {"schedule": {"pause_status": st}}}
        return ok([job] if st else [])

    def _launchctl(self, a: list[str]) -> Result:
        if a[0] == "pgrep":
            self.straggler -= 1
            return Result(0, "4242\n", "") if self.straggler >= 0 else Result(1, "", "")
        if a[1] == "bootout":
            self.launched = False
            return Result(0, "", "")
        if a[2].count("/") == 1:  # the domain itself
            return Result(0, "", "") if self.gui else Result(112, "", "Could not find domain")
        if not self.gui:
            return Result(112, "", "Could not find domain")
        state = "running" if self.agent_running else "not running"
        return Result(0, f"\tstate = {state}\n", "") if self.launched else Result(113, "", "")

    def _id(self, name: str) -> int:
        return sorted(self.jobs).index(name) + 1 if name in self.jobs else 0

    def _update(self, a: list[str]) -> Result:
        """`jobs update`: the schedule's new pause status lands on the job with that id."""
        body = json.loads(a[a.index("--json") + 1])
        (name,) = [n for n in self.jobs if self._id(n) == body["job_id"]]
        self.jobs[name] = body["new_settings"]["schedule"]["pause_status"]
        return ok({})

    def _answer(self, verb: str, a: list[str]) -> Result:
        if verb == "version":
            return Result(0, "Databricks CLI v1.26.0\n", "")
        answers: dict[str, Any] = {
            "current-user me": {"userName": "owner@example.com"},
            "agent me": {"userName": "a-1"},
            "metastores current": {"default_catalog_name": "workspace"},
            "service-principal-secrets-proxy create": {"id": "s-1", "secret": FAKE_SECRET},
            "catalogs get": {"name": a[3]},
            "warehouses list": self.warehouses,
            "schemas list": [{"name": n} for n in self.schemas],
            "service-principals list": self.principals,
            "secrets list-secrets": self.secrets,
            "bundle plan": self.plan,
            "git-credentials list": self.git_credentials,
        }
        if verb == "genie list-spaces":
            # A new space lists after `list_lag` more list calls, as the API does after a create.
            if self.pending and self.list_lag <= 0:
                self.spaces += self.pending
                self.pending = []
            self.list_lag -= 1
            return ok({"spaces": self.spaces})
        if verb in answers:
            return ok(answers[verb])
        if verb in ("genie create-space", "genie update-space"):
            return self._genie_write(verb, a)
        if verb == "tables list":
            schema = a[4].removeprefix("dev_")
            return ok([{"name": t} for t in self.tables.get(schema, [])])
        if verb == "apps get":
            return ok(self.app) if self.app else Result(1, "", "Error: App does not exist.\n")
        if verb in ("workspace list", "workspace delete") and self.artifacts is not None:
            return self._artifacts(verb, a)
        if verb == "workspace export":
            return (
                Result(0, self.metadata, "")
                if self.metadata
                else Result(1, "", f"Error: Path ({a[3]}) doesn't exist.\n")
            )
        return Result(0, "{}", "")

    def _artifacts(self, verb: str, a: list[str]) -> Result:
        """`workspace list` of a folder's direct children, and a recursive `workspace delete`."""
        held = self.artifacts or {}
        if verb == "workspace delete":
            self.artifacts = {k: v for k, v in held.items() if not k.startswith(a[3] + "/")}
            self.artifacts.pop(a[3], None)
            return ok({})
        bare = a[3].removeprefix("/Workspace")  # the API may answer without that prefix
        kids = [{"path": k, **v} for k, v in held.items()
                if k.rsplit("/", 1)[0].removeprefix("/Workspace") == bare]  # fmt: skip
        return ok(kids) if kids else Result(1, "", f"Error: Path ({a[3]}) doesn't exist.\n")


def agent_installed(c: Ctx) -> None:
    """A Mac where the agent's profile holds a secret and its LaunchAgent is written."""
    c.cfg_file.write_text(
        f"[p]\nhost = {HOST}\n\n[weather-signal-agent]\nhost = {HOST}\nclient_id = a-1\n"
        "client_secret = already-there\n",
        encoding="utf-8",
    )
    path = launchd.plist_path(c.home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        launchd.plist(
            python=c.python, profile="weather-signal-agent", databricks_dir="/bin",
            home=c.home, prefix=c.scope.prefix,
        )
    )  # fmt: skip


def reader_granted(c: Ctx, ws: Workspace) -> None:
    """dev's reader as bootstrap leaves it: its exact grants, its record beside the keychain item."""
    for kind, name, want in reader.securables(c):
        ws.uc_grants[(kind, name)] = {"rd-1": set(want), "app-1": {"SELECT"}}
    c.state_dir.mkdir(parents=True, exist_ok=True)
    (c.state_dir / reader.RECORD).write_text(
        json.dumps({"host": HOST, "client_id": "rd-1"}) + "\n", encoding="utf-8"
    )


def app_deployed(c: Ctx) -> None:
    """The App's last good deployment on this machine was of this tree's app/."""
    c.state_dir.mkdir(parents=True, exist_ok=True)
    stamp = c.state_dir / f"app-{c.scope.target}-{c.scope.prefix}.digest"
    stamp.write_text(wheel.digest(c.repo, wheel.APP) + "\n", encoding="utf-8")


def whole_archive(root: Path) -> Path:
    """A data folder holding what preflight requires: each weather source, a Yahoo history per ticker."""
    chart = "https://query1.finance.yahoo.com/v8/finance/chart/{}"
    have = [("open-meteo-era5", "x"), ("open-meteo-previous-runs", "x")]
    for source, endpoint in have + [("yahoo", chart.format(t)) for t in config.TICKERS]:
        env = {
            "source": source,
            "slot": "2026-11-01..2026-11-10",
            "request": {"endpoint": endpoint},
        }
        leaf = root / "raw" / source / "2026/11/01/00"
        leaf.mkdir(parents=True, exist_ok=True)
        name = endpoint.rsplit("/", 1)[-1]
        (leaf / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(env).encode()))
    (root / "manifest.json").write_text('{"files": []}', encoding="utf-8")
    return root


@pytest.fixture
def ws() -> Workspace:
    return Workspace()


@pytest.fixture
def ctx(ws: Workspace, tmp_path: Path) -> Ctx:
    key = tmp_path / "API_KEY"
    key.write_text("k-123\n", encoding="utf-8")
    archive = whole_archive(tmp_path / "data")
    store = FakeStore()
    store.files["/Volumes/workspace/dev_signals/ui/snapshot.json"] = b"{}"
    c = Ctx(
        scope=scope.build("p", "dev", None, "workspace"),
        run=ws,
        sql=lambda q: [{"n": 3369}],
        store=store,
        list_volume=lambda root: {},
        setup=lambda *a: c.setups.append(a),  # type: ignore[attr-defined]
        champion_tags=lambda s: {"fit_as_of": "2026-01-02T21:30:00Z", "fit": phases.TRAIN_FIT},
        now=lambda: datetime(2026, 11, 18, 12, 0, tzinfo=UTC),
        sleep=lambda s: None,
        say=lambda line: c.lines.append(line),  # type: ignore[attr-defined]
        key_file=key,
        repo=REPO,
        seed_from=archive,
        importable=lambda m: True,
    )
    c.home, c.cfg_file, c.python = tmp_path / "home", tmp_path / "databrickscfg", "/venv/bin/python"
    c.platform = "darwin"
    c.state_dir, c.linked_main = tmp_path / "state", lambda repo: None
    app_deployed(c)
    agent_installed(c)
    reader_granted(c, ws)
    c.setups = []  # type: ignore[attr-defined]
    c.lines = []  # type: ignore[attr-defined]
    return c


from tests.unit.deploy.proof_world import p  # noqa: E402, F401  (the proof's fixture)
