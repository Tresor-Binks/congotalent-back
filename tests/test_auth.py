from datetime import timedelta

import jwt

from app.core.config import get_settings
from app.database.base import utcnow
from app.database.connection import get_sessionmaker
from app.models import User
from conftest import PASSWORD


def register(world, expect, **over):
    body = {"gender": "male", "firstName": "A", "lastName": "B", "email": "a@test.cg", "phone": "+242 06 123 45 67",
            "city": "Oyo", "gender": "male", "password": PASSWORD, **over}
    return world.anonymous.post("/auth/register/personal", body, expect=expect)


def test_registration_validation(world):
    register(world, 201)
    assert register(world, 409, email="A@TEST.CG")["error"]["code"] == "email_taken"
    for field, value in (("password", "faible"), ("phone", "123"), ("email", "pas-un-mail"),
                         ("city", "Paris"), ("firstName", "  ")):
        error = register(world, 422, **{"email": "b@test.cg", field: value})["error"]
        assert field in error["fields"], error
    assert world.anonymous.post("/auth/email-available", {"email": "a@test.cg"}) == {"available": False}


def test_client_cannot_choose_its_role_or_status(world):
    for extra in ({"role": "admin"}, {"status": "active"}, {"isAdmin": True}):
        register(world, 422, **extra)
    me = world.personal()
    me.patch("/users/me", {"role": "admin"}, expect=422)
    company = world.company()
    company.patch("/companies/me", {"verification": "verified"}, expect=422)
    company.patch("/users/me", {"headline": "x"}, expect=403)
    me.patch("/companies/me", {"name": "x"}, expect=403)


def test_password_is_hashed(world):
    account = world.personal()
    with get_sessionmaker()() as db:
        stored = db.get(User, int(account.id)).password_hash
    assert stored.startswith("$argon2id$") and PASSWORD not in stored


def test_login_errors_are_generic_and_rate_limited(world):
    email = world.personal().user["email"]
    wrong = world.anonymous.post("/auth/login", {"email": email, "password": "x"}, expect=401)
    unknown = world.anonymous.post("/auth/login", {"email": "zz@test.cg", "password": "x"}, expect=401)
    assert wrong == unknown
    for _ in range(4):
        world.anonymous.post("/auth/login", {"email": email, "password": "x"}, expect=401)
    world.anonymous.post("/auth/login", {"email": email, "password": PASSWORD}, expect=429)


def test_tokens_rotation_reuse_logout_and_password(world):
    account = world.personal()
    first = account.session["refreshToken"]
    second = world.anonymous.post("/auth/refresh", {"refreshToken": first})
    # Réutiliser un jeton déjà consommé ferme toutes les sessions.
    world.anonymous.post("/auth/refresh", {"refreshToken": first}, expect=401)
    world.anonymous.post("/auth/refresh", {"refreshToken": second["refreshToken"]}, expect=401)
    account.get("/auth/me", expect=401)

    account = world.login(account.user["email"])
    world.anonymous.post("/auth/logout", {"refreshToken": account.session["refreshToken"]}, expect=204)
    world.anonymous.post("/auth/refresh", {"refreshToken": account.session["refreshToken"]}, expect=401)

    account = world.login(account.user["email"])
    account.post("/auth/password", {"currentPassword": "faux", "newPassword": "Nouveau123"}, expect=400)
    tokens = account.post("/auth/password", {"currentPassword": PASSWORD, "newPassword": "Nouveau123"})
    account.get("/auth/me", expect=401)
    account.session = tokens
    account.get("/auth/me")
    world.login(account.user["email"], "Nouveau123")


def test_forged_or_expired_tokens_are_refused(world):
    account = world.personal()
    secret = get_settings().jwt_secret.get_secret_value()
    claims = {"sub": account.id, "tv": 0, "type": "access", "exp": utcnow() + timedelta(minutes=5)}
    for token in (
        jwt.encode(claims, "x" * 48, algorithm="HS256"),
        jwt.encode({**claims, "exp": utcnow() - timedelta(minutes=1)}, secret, algorithm="HS256"),
        "n-importe-quoi",
    ):
        world.anonymous.get("/auth/me", expect=401, headers={"Authorization": f"Bearer {token}"})
    world.anonymous.get("/auth/me", expect=401)
    world.anonymous.get("/posts", expect=401, headers={"Authorization": "Bearer faux"})
