"""Les tests s'exécutent sur un vrai MySQL : la base TEST_DATABASE_URL est VIDÉE."""

import os
import secrets
import tempfile
from pathlib import Path

import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
_env = {**dotenv_values(ROOT / ".env"), **os.environ}
TEST_URL = _env.get("TEST_DATABASE_URL")
if not TEST_URL or not TEST_URL.split("?")[0].endswith("_test"):
    raise pytest.UsageError("TEST_DATABASE_URL doit désigner une base dont le nom finit par « _test ».")

os.environ.update(
    APP_ENV="test", DATABASE_URL=TEST_URL, JWT_SECRET=secrets.token_urlsafe(48),
    UPLOAD_DIR=tempfile.mkdtemp(prefix="ct-files-"), ADMIN_EMAIL="admin@congotalent.cg",
    ADMIN_PASSWORD="Administrateur2027!", CORS_ORIGINS="http://localhost:3000",
    LOGIN_MAX_FAILURES="5",
)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.cli import create_admin, init_reference  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.connection import get_engine, get_sessionmaker  # noqa: E402
from app.main import app  # noqa: E402
from app.utils.rate_limit import login_limiter  # noqa: E402

PASSWORD = "Motdepasse1"


def _wipe(drop: bool = False):
    with get_engine().begin() as db:
        db.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        names = [r[0] for r in db.execute(text("SHOW TABLES"))]
        for name in names:
            if drop:
                db.execute(text(f"DROP TABLE `{name}`"))
            elif name != "alembic_version":
                db.execute(text(f"TRUNCATE TABLE `{name}`"))
        db.execute(text("SET FOREIGN_KEY_CHECKS=1"))


@pytest.fixture(scope="session", autouse=True)
def schema():
    _wipe(drop=True)
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")  # les tests passent par la migration
    yield
    assert set(Base.metadata.tables)


@pytest.fixture(autouse=True)
def clean(schema):
    _wipe()
    login_limiter.reset()
    with get_sessionmaker()() as db:
        init_reference(db)
    yield


class Account:
    """Un client HTTP authentifié."""

    def __init__(self, http: TestClient, session: dict | None = None):
        self.http = http
        self.session = session or {}
        self.user = self.session.get("user", {})
        self.id = self.user.get("id")

    def request(self, method: str, path: str, expect: int | None = None, **kwargs):
        headers = kwargs.pop("headers", {})
        if token := self.session.get("accessToken"):
            headers["Authorization"] = f"Bearer {token}"
        url = path if path.startswith("/api") or path == "/health" else f"/api/v1{path}"
        response = self.http.request(method, url, headers=headers, **kwargs)
        ok = response.status_code == expect if expect else response.status_code < 300
        assert ok, f"{method} {url} -> {response.status_code} {response.text[:600]}"
        if response.headers.get("content-type", "").startswith("application/json"):
            return response.json()
        return response

    def get(self, path, expect=None, **kw):
        return self.request("GET", path, expect, **kw)

    def post(self, path, json=None, expect=None, **kw):
        return self.request("POST", path, expect, json=json, **kw) if json is not None else self.request("POST", path, expect, **kw)

    def patch(self, path, json, expect=None):
        return self.request("PATCH", path, expect, json=json)

    def put(self, path, json=None, expect=None):
        return self.request("PUT", path, expect, **({"json": json} if json is not None else {}))

    def delete(self, path, expect=None):
        return self.request("DELETE", path, expect)

    def upload(self, kind: str, name="cv.pdf", data=b"%PDF-1.4 fictif", expect=None):
        return self.request("POST", "/files", expect, data={"kind": kind}, files={"file": (name, data)})


class World:
    def __init__(self, http):
        self.http = http
        self.anonymous = Account(http)
        self._n = 0

    def personal(self, **over) -> Account:
        self._n += 1
        body = {"firstName": "Grâce", "lastName": f"Test{self._n}", "email": f"p{self._n}@test.cg",
                "phone": "+242 06 123 45 67", "city": "Pointe-Noire", "gender": "male", "password": PASSWORD, **over}
        return Account(self.http, self.anonymous.post("/auth/register/personal", body, expect=201))

    def company(self, **over) -> Account:
        self._n += 1
        body = {
            "name": f"Société {self._n}", "legalName": f"Société {self._n} SARL", "email": f"c{self._n}@test.cg",
            "phone": "+242 05 123 45 67", "sector": "Industrie", "city": "Pointe-Noire",
            "address": "1 avenue Test", "legalForm": "SARL", "rccm": f"CG-{self._n}", "niu": "M1",
            "representative": "Jean Mav", "representativeRole": "Gérant", "description": "Activité de test",
            "password": PASSWORD, **over,
        }
        return Account(self.http, self.anonymous.post("/auth/register/company", body, expect=201))

    def admin(self) -> Account:
        with get_sessionmaker()() as db:
            create_admin(db, "admin@congotalent.cg", "Administrateur2027!")
        return self.login("admin@congotalent.cg", "Administrateur2027!")

    def login(self, email, password=PASSWORD) -> Account:
        return Account(self.http, self.anonymous.post("/auth/login", {"email": email, "password": password}))


def offer(**over) -> dict:
    return {"type": "offer", "title": "Technicien de maintenance", "description": "Entretien des machines",
            "sector": "Industrie", "city": "Pointe-Noire", "contract": "CDI", "experience": "1 à 2 ans",
            "qualifications": "Sérieux", "responsibilities": "Entretenir", "skills": ["Hydraulique"],
            "salaryMin": 200000, "salaryMax": 300000, **over}


def job_request(**over) -> dict:
    return {"type": "request", "title": "Chauffeur", "description": "Je cherche un poste",
            "sector": "Transport et logistique", "city": "Brazzaville", "contract": "CDD",
            "experience": "3 à 5 ans", "skills": ["Permis C"], **over}


@pytest.fixture
def world():
    with TestClient(app) as http:
        yield World(http)
