"""Instantané de l'application, suppression de compte et dépannage de mot de passe."""

from app.cli import reset_password
from app.database.connection import get_sessionmaker

from conftest import PASSWORD, offer


def test_sync_hides_private_data_from_others(world):
    boss = world.company()
    seeker = world.personal(email="secret@test.cg")
    boss.post("/posts", offer(), expect=201)

    anonymous = world.anonymous.get("/sync")
    assert anonymous["me"] is None and anonymous["applications"] == [] and anonymous["activity"] == []
    company = anonymous["companies"][0]
    assert company["rccm"] == "" and company["documents"] == []
    assert all(u["passwordDigest"] == "" for u in anonymous["users"])
    assert "secret@test.cg" not in str(anonymous)

    other = world.personal().get("/sync")
    assert "secret@test.cg" not in str(other)
    assert seeker.get("/sync")["me"] == seeker.id


def test_delete_own_account_requires_password(world):
    seeker = world.personal(email="adieu@test.cg")
    seeker.post("/auth/delete-account", {"password": "Mauvais123"}, expect=400)
    seeker.post("/auth/delete-account", {"password": PASSWORD}, expect=204)
    seeker.get("/auth/me", expect=401)
    world.anonymous.post("/auth/login", {"email": "adieu@test.cg", "password": PASSWORD}, expect=401)


def test_operator_can_reset_a_password(world):
    seeker = world.personal(email="oubli@test.cg")
    with get_sessionmaker()() as db:
        reset_password(db, "oubli@test.cg", "Nouveau123")
    seeker.get("/auth/me", expect=401)
    world.login("oubli@test.cg", "Nouveau123")
