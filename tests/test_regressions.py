"""Défauts trouvés en relecture, chacun avec son test."""

from datetime import timedelta

from app.database.base import local_today
from app.database.connection import get_sessionmaker
from app.models import Post
from conftest import PASSWORD, job_request, offer


def test_legal_representative_is_not_public(world):
    company = world.company(representative="Jean-Secret Mabiala")
    company.post("/posts", offer())
    item = world.anonymous.get("/posts")["items"][0]
    assert "Secret" not in str(item)
    assert world.anonymous.get("/posts?q=Secret")["total"] == 0


def test_address_variants_do_not_escape_the_login_limit(world):
    world.personal(email="admin.cible@test.cg")
    for _ in range(5):
        world.anonymous.post("/auth/login", {"email": "admin.cible@test.cg", "password": "x"}, expect=401)
    for variant in ("àdmin.cible@test.cg", "admin\u200b.cible@test.cg", "admin\x00.cible@test.cg",
                    "ａdmin.cible@test.cg"):
        world.anonymous.post("/auth/login", {"email": variant, "password": PASSWORD}, expect=401)


def test_revoked_token_from_another_device_keeps_the_current_session(world):
    a = world.personal()
    b = world.login(a.user["email"])
    a.session = a.post("/auth/password", {"currentPassword": PASSWORD, "newPassword": "Nouveau123"})
    world.anonymous.post("/auth/refresh", {"refreshToken": b.session["refreshToken"]}, expect=401)
    a.get("/auth/me")
    world.anonymous.post("/auth/refresh", {"refreshToken": a.session["refreshToken"]})


def test_owner_can_delete_an_old_cv_still_attached_to_a_request(world):
    me, reader = world.personal(), world.personal()
    old = me.upload("cv")
    post = me.post("/posts", job_request(cvFileId=int(old["id"])))
    me.upload("cv", "nouveau.pdf")
    me.delete(f"/files/{old['id']}", expect=204)
    assert reader.get(f"/posts/{post['id']}")["cv"] is None
    reader.get(old["url"], expect=404)


def test_deadline_bounds(world):
    company, me = world.company(), world.personal()
    company.post("/posts", offer(deadline="9999-12-31"), expect=422)
    post = company.post("/posts", offer(deadline=str(local_today())))
    me.post(f"/posts/{post['id']}/applications", {}, expect=201)
    with get_sessionmaker()() as db:
        db.get(Post, int(post["id"])).deadline = local_today() - timedelta(days=1)
        db.commit()
    error = world.personal().post(f"/posts/{post['id']}/applications", {}, expect=409)
    assert error["error"]["code"] == "deadline_passed"


def test_notification_actor_and_admin_filters(world):
    admin, company, person = world.admin(), world.company(), world.personal()
    post = person.post("/posts", offer())
    company.put(f"/posts/{post['id']}/like")
    note = next(n for n in person.get("/notifications")["items"] if n["type"] == "interaction")
    assert note["actorName"] == company.user["company"]["name"]
    assert note["actorCompanyId"] == company.user["company"]["id"]
    candidate = world.personal()
    candidate.post(f"/posts/{post['id']}/applications", {})
    assert admin.get(f"/admin/applications?applicantId={candidate.id}")["total"] == 1
    assert admin.get(f"/admin/applications?applicantId={person.id}")["total"] == 0
    candidate.post(f"/posts/{post['id']}/reports", {"reason": "Autre motif"})
    assert admin.get(f"/admin/reports?postId={post['id']}")["total"] == 1
    assert admin.get("/admin/reports?postId=999999")["total"] == 0
