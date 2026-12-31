"""Sexe des particuliers, mot de passe oublié par e-mail, notifications push."""
import base64
import os

import pytest
from pydantic import SecretStr

import urllib.parse

from app.core.config import get_settings
from app.services import push, reset

from conftest import PASSWORD, offer


def test_gender_is_required_and_editable(world):
    body = {"firstName": "A", "lastName": "B", "email": "g@test.cg", "phone": "+242061234567",
            "city": "Oyo", "password": PASSWORD}
    world.anonymous.post("/auth/register/personal", body, expect=422)
    session = world.anonymous.post("/auth/register/personal", {**body, "gender": "male"}, expect=201)
    assert session["user"]["gender"] == "male"
    person = world.login("g@test.cg", PASSWORD)
    person.patch("/users/me", {"gender": "female"})
    assert person.get("/sync")["users"][0]["gender"] == "female"


def test_password_reset_by_email(world, monkeypatch):
    person = world.personal(email="code@test.cg")
    world.anonymous.post("/auth/forgot-password", {"email": "code@test.cg"}, expect=503)
    sent = []
    monkeypatch.setattr(get_settings(), "smtp_host", "smtp.test")
    monkeypatch.setattr(reset, "send_mail", lambda to, subject, body: sent.append((to, body)))
    world.anonymous.post("/auth/forgot-password", {"email": "inconnu@test.cg"}, expect=204)
    assert sent == []
    world.anonymous.post("/auth/forgot-password", {"email": "code@test.cg"}, expect=204)
    code = sent[0][1].split("code : ")[1][:6]
    wrong = "000000" if code != "000000" else "111111"
    base = {"email": "code@test.cg", "password": "Nouveau123"}
    world.anonymous.post("/auth/reset-password", {**base, "code": wrong}, expect=400)
    world.anonymous.post("/auth/reset-password", {**base, "code": code}, expect=204)
    world.anonymous.post("/auth/reset-password", {**base, "code": code}, expect=400)
    person.get("/auth/me", expect=401)
    world.login("code@test.cg", "Nouveau123")


SUBSCRIPTION = {"endpoint": "https://fcm.googleapis.com/fcm/send/appareil-de-test",
                "p256dh": "B" * 87, "auth": "a" * 22}


def test_push_goes_to_the_recipient_devices(world, monkeypatch):
    sent = []
    monkeypatch.setattr(get_settings(), "vapid_private_key", SecretStr(push.new_private_key()))
    monkeypatch.setattr(push._pool, "submit", lambda task, items: task(items))
    boss, seeker = world.company(), world.personal()
    boss.post("/devices", SUBSCRIPTION, expect=204)
    monkeypatch.setattr(push, "send", lambda s, title, body, route: sent.append(s["endpoint"]) or True)
    post = boss.post("/posts", offer(), expect=201)
    seeker.post(f"/posts/{post['id']}/applications", {"message": "Bonjour"}, expect=201)
    assert sent and set(sent) == {SUBSCRIPTION["endpoint"]}
    boss.post("/devices/remove", {"endpoint": SUBSCRIPTION["endpoint"]}, expect=204)
    sent.clear()
    seeker.post(f"/posts/{post['id']}/comments", {"text": "Question"}, expect=201)
    assert sent == []


@pytest.mark.parametrize("endpoint", [
    "http://fcm.googleapis.com/fcm/send/abcdefgh", "https://127.0.0.1/abcdefgh",
    "https://exemple.cg/abcdefghijklm", "https://fauxgoogleapis.com/abcdefgh",
    "https://fcm.googleapis.com:8000/abcdefgh",
])
def test_push_only_contacts_browser_services(world, endpoint):
    world.personal().post("/devices", {**SUBSCRIPTION, "endpoint": endpoint}, expect=422)


def test_push_message_is_encrypted_and_signed(monkeypatch):
    import requests
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    monkeypatch.setattr(get_settings(), "vapid_private_key", SecretStr(push.new_private_key()))
    browser = ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    calls = []

    def fake(url, data=None, headers=None, timeout=None, **_):
        calls.append((url, data, {k.lower(): v for k, v in headers.items()}))
        response = requests.Response()
        response.status_code = 201 if len(calls) == 1 else 410
        return response

    monkeypatch.setattr(requests, "post", fake)
    info = {"endpoint": SUBSCRIPTION["endpoint"],
            "keys": {"p256dh": base64.urlsafe_b64encode(browser).decode().rstrip("="),
                     "auth": base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip("=")}}
    assert push.send(info, "Titre secret", "Texte", "/notifications")
    url, data, headers = calls[0]
    assert url == SUBSCRIPTION["endpoint"] and b"Titre secret" not in data
    assert headers["content-encoding"] == "aes128gcm" and headers["authorization"].startswith("vapid t=")
    assert headers["authorization"].endswith(push.public_key(push.private_key()))
    # Abonnement disparu : le serveur doit l'oublier.
    assert not push.send(info, "Titre", "Texte", "/notifications")


def test_push_key_is_published_only_when_configured(world, monkeypatch):
    world.anonymous.get("/push/public-key", expect=503)
    monkeypatch.setattr(get_settings(), "vapid_private_key", SecretStr(push.new_private_key()))
    assert len(world.anonymous.get("/push/public-key")["publicKey"]) == 87
