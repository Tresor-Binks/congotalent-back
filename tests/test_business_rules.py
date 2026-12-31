"""Les dix règles métier du cahier des charges, dans l'ordre."""

from conftest import job_request, offer


def ids(page):
    return [p["id"] for p in page["items"]]


def test_01_personal_request_is_public_immediately(world):
    post = world.personal().post("/posts", job_request(), expect=201)
    assert post["status"] == "active" and post["kind"] == "request"
    assert post["id"] in ids(world.anonymous.get("/posts"))


def test_02_personal_offer_is_public_immediately(world):
    post = world.personal().post("/posts", offer(title="Recherche nounou"), expect=201)
    assert post["kind"] == "personalOffer" and post["companyId"] is None
    assert post["id"] in ids(world.anonymous.get("/posts"))


def test_03_unverified_company_publishes_immediately(world):
    company = world.company()
    assert company.user["company"]["verification"] == "unverified" and company.user["status"] == "active"
    post = company.post("/posts", offer(), expect=201)
    assert post["status"] == "active" and post["company"]["verification"] == "unverified"
    assert post["id"] in ids(world.anonymous.get("/posts"))


def test_04_unverified_company_reads_and_handles_applications(world):
    company, candidate = world.company(), world.personal()
    post = company.post("/posts", offer())
    sent = candidate.post(f"/posts/{post['id']}/applications", {"message": "Bonjour"}, expect=201)
    received = company.get("/applications/received")
    assert ids(received) == [sent["id"]]
    assert received["items"][0]["applicant"]["phone"] == "+242 06 123 45 67"
    updated = company.patch(f"/applications/{sent['id']}/status", {"status": "interview", "note": "Lundi 9 h"})
    assert [e["status"] for e in updated["history"]] == ["pending", "interview"]


def test_05_company_cannot_apply(world):
    post = world.company().post("/posts", offer())
    error = world.company().post(f"/posts/{post['id']}/applications", {}, expect=403)
    assert error["error"]["code"] == "role_forbidden"


def test_06_company_cannot_publish_a_request(world):
    company = world.company()
    company.post("/posts", job_request(), expect=403)
    assert world.anonymous.get("/posts")["total"] == 0


def test_07_rejected_company_stays_active(world):
    admin, company = world.admin(), world.company()
    company_id = company.user["company"]["id"]
    before = company.post("/posts", offer())
    admin.post(f"/admin/companies/{company_id}/reject", {"reason": "RCCM illisible"})
    me = company.get("/auth/me")
    assert me["status"] == "active" and me["company"]["verification"] == "rejected"
    assert me["company"]["rejectionReason"] == "RCCM illisible" and me["company"]["isActive"]
    after = company.post("/posts", offer(title="Soudeur"), expect=201)
    public = ids(world.anonymous.get("/posts"))
    assert before["id"] in public and after["id"] in public
    world.login(me["email"])


def test_08_no_publication_waits_for_the_administrator(world):
    """Aucun administrateur n'existe ici : les trois publications sont pourtant en ligne."""
    person, company = world.personal(), world.company()
    created = [person.post("/posts", job_request()), person.post("/posts", offer()), company.post("/posts", offer())]
    assert sorted(ids(world.anonymous.get("/posts"))) == sorted(p["id"] for p in created)
    assert {p["moderationStatus"] for p in created} == {"visible"}


def test_09_suspended_account_loses_access(world):
    admin, company, candidate = world.admin(), world.company(), world.personal()
    post = company.post("/posts", offer())
    admin.post(f"/admin/users/{company.id}/suspend", {}, expect=422)  # motif obligatoire
    admin.post(f"/admin/users/{company.id}/suspend", {"reason": "Annonces trompeuses"})
    company.get("/auth/me", expect=401)  # jeton invalidé
    company.post("/posts", offer(), expect=401)
    world.anonymous.post("/auth/refresh", {"refreshToken": company.session["refreshToken"]}, expect=401)
    error = world.anonymous.post("/auth/login", {"email": company.user["email"], "password": "Motdepasse1"}, expect=403)
    assert error["error"]["code"] == "account_suspended" and "Annonces trompeuses" in error["error"]["message"]
    assert world.anonymous.get("/posts")["total"] == 0
    candidate.get(f"/posts/{post['id']}", expect=404)
    candidate.post(f"/posts/{post['id']}/applications", {}, expect=404)

    admin.post(f"/admin/users/{company.id}/reactivate")
    again = world.login(company.user["email"])
    again.post("/posts", offer(title="Retour"), expect=201)
    assert world.anonymous.get("/posts")["total"] == 2


def test_10_private_data_is_not_reachable(world):
    company, other_company = world.company(), world.company()
    candidate, stranger = world.personal(), world.personal()
    post = company.post("/posts", offer())
    cv = candidate.upload("cv", expect=201)
    application = candidate.post(f"/posts/{post['id']}/applications", {"cvFileId": int(cv["id"])})

    for intruder in (stranger, other_company):
        intruder.get(f"/applications/{application['id']}", expect=404)
        intruder.get(cv["url"], expect=404)
    world.anonymous.get(cv["url"], expect=404)
    world.anonymous.get(f"/applications/{application['id']}", expect=401)
    assert company.get(cv["url"]).content.startswith(b"%PDF")

    other_company.patch(f"/applications/{application['id']}/status", {"status": "accepted"}, expect=404)
    candidate.patch(f"/applications/{application['id']}/status", {"status": "accepted"}, expect=403)
    other_company.get(f"/applications/received?postId={post['id']}", expect=403)
    stranger.request("PUT", f"/posts/{post['id']}", expect=403, json={k: v for k, v in offer().items() if k != "type"})
    other_company.delete(f"/posts/{post['id']}", expect=403)
    stranger.delete(f"/files/{cv['id']}", expect=404)
    other = stranger.post("/posts", offer())
    stranger.post(f"/posts/{other['id']}/applications", {}, expect=403)  # sa propre offre
    candidate.post(f"/posts/{other['id']}/applications", {"cvFileId": int(cv["id"])}, expect=201)
    company.post("/posts", offer(cvFileId=int(cv["id"])), expect=422)

    # Coordonnées masquées par défaut, visibles du recruteur qui a reçu la candidature.
    assert other_company.get(f"/users/{candidate.id}")["phone"] is None
    assert company.get(f"/users/{candidate.id}")["phone"] == "+242 06 123 45 67"
    for member in (company, candidate):
        member.get("/admin/users", expect=403)
    world.anonymous.get("/admin/stats", expect=401)
