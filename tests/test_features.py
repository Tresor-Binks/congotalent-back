from datetime import date, timedelta

from conftest import job_request, offer

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


def test_profile_and_privacy(world):
    me, other = world.personal(), world.personal()
    updated = me.patch("/users/me", {
        "headline": "Comptable", "skills": ["Excel"], "profileSearchable": False,
        "experiences": [{"title": "Aide-comptable", "place": "Dolisie"}], "educations": [{"title": "Licence"}],
    })
    assert updated["experiences"][0]["title"] == "Aide-comptable" and updated["educations"][0]["title"] == "Licence"
    again = me.patch("/users/me", {"experiences": []})
    assert again["experiences"] == [] and len(again["educations"]) == 1
    seen = other.get(f"/users/{me.id}")
    assert seen["headline"] == "Comptable" and seen["skills"] == [] and not seen["careerVisible"]
    me.patch("/users/me", {"profileSearchable": True, "phonePublic": True})
    seen = world.anonymous.get(f"/users/{me.id}")
    assert seen["skills"] == ["Excel"] and seen["phone"] and seen["email"] is None
    world.anonymous.get(f"/users/{world.company().id}", expect=404)


def test_files(world):
    me, company = world.personal(), world.company()
    me.upload("cv", data=b"ceci n'est pas un PDF", expect=415)
    me.upload("photo", "p.png", b"<svg/>", expect=415)
    me.upload("logo", "l.png", PNG, expect=403)
    company.upload("cv", expect=403)
    me.upload("cv", data=b"%PDF-" + b"0" * (8 * 1024 * 1024), expect=413)
    photo = me.upload("photo", "../../etc/p.png", PNG)
    assert photo["name"] == "p.png" and photo["contentType"] == "image/png"
    assert me.get("/auth/me")["photoUrl"] == photo["url"]
    assert world.anonymous.get(photo["url"]).content == PNG
    newer = me.upload("photo", "p2.png", PNG)
    world.anonymous.get(photo["url"], expect=404)  # remplacée, donc supprimée
    me.delete(f"/files/{newer['id']}", expect=204)
    assert me.get("/auth/me")["photoUrl"] is None
    logo = company.upload("logo", "l.png", PNG)
    company_id = company.user["company"]["id"]
    assert world.anonymous.get(f"/companies/{company_id}")["logoUrl"] == logo["url"]
    for _ in range(3):
        company.upload("verification")
    company.upload("verification", expect=409)
    proof = company.get("/companies/me")["documents"][0]
    me.get(proof["url"], expect=404)
    world.admin().get(proof["url"])


def test_cv_sent_with_an_application_survives_its_replacement(world):
    company, me = world.company(), world.personal()
    post = company.post("/posts", offer())
    old = me.upload("cv")
    me.post(f"/posts/{post['id']}/applications", {"cvFileId": int(old["id"])})
    me.upload("cv", "nouveau.pdf")
    assert me.get("/auth/me")["cv"]["name"] == "nouveau.pdf"
    company.get(old["url"])
    me.delete(f"/files/{old['id']}", expect=404)


def test_application_rules(world):
    company, me = world.company(), world.personal()
    post = company.post("/posts", offer())
    url = f"/posts/{post['id']}/applications"
    me.post(url, {})
    assert me.post(url, {}, expect=409)["error"]["code"] == "already_applied"
    assert me.get("/applications/mine")["total"] == 1
    assert me.get(f"/posts/{post['id']}")["applied"] is True
    assert me.get(f"/posts/{post['id']}")["applicationsCount"] is None
    assert company.get(f"/posts/{post['id']}")["applicationsCount"] == 1
    other = world.personal()
    company.patch(f"/posts/{post['id']}/status", {"status": "closed"})
    assert other.post(url, {}, expect=409)["error"]["code"] == "offer_closed"
    request = world.personal().post("/posts", job_request())
    other.post(f"/posts/{request['id']}/applications", {}, expect=409)


def test_personal_recruiter_receives_applications(world):
    recruiter, candidate = world.personal(), world.personal()
    post = recruiter.post("/posts", offer(title="Gardien de nuit"))
    sent = candidate.post(f"/posts/{post['id']}/applications", {})
    assert recruiter.get("/applications/received")["total"] == 1
    recruiter.patch(f"/applications/{sent['id']}/status", {"status": "accepted"})
    notes = candidate.get("/notifications")["items"]
    assert notes[0]["type"] == "status" and notes[0]["status"] == "accepted"


def test_drafts_edit_close_delete(world):
    company, me = world.company(), world.personal()
    company.post("/posts", offer(description=""), expect=422)
    draft = company.post("/posts", {**offer(description="", qualifications=""), "draft": True})
    assert draft["status"] == "draft" and world.anonymous.get("/posts")["total"] == 0
    me.get(f"/posts/{draft['id']}", expect=404)
    company.patch(f"/posts/{draft['id']}/status", {"status": "active"}, expect=409)
    body = {k: v for k, v in offer(title="Publiée").items() if k != "type"}
    online = company.put(f"/posts/{draft['id']}", {**body, "publish": True})
    assert online["status"] == "active" and online["title"] == "Publiée"
    edited = company.put(f"/posts/{draft['id']}", {**body, "skills": ["A", "B"]})
    assert edited["skills"] == ["A", "B"] and edited["status"] == "active"
    company.patch(f"/posts/{draft['id']}/status", {"status": "closed"})
    assert world.anonymous.get("/posts")["total"] == 0
    assert company.get("/posts/mine?status=closed")["total"] == 1
    me.post(f"/posts/{draft['id']}/applications", {}, expect=409)
    company.delete(f"/posts/{draft['id']}", expect=204)
    company.get(f"/posts/{draft['id']}", expect=404)


def test_field_checks(world):
    company = world.company()
    for over in ({"salaryMin": 5, "salaryMax": 1}, {"deadline": str(date.today() - timedelta(days=1))},
                 {"sector": "Inconnu"}, {"experience": "10 ans"}, {"positions": 0}, {"views": 999},
                 {"status": "active"}):
        company.post("/posts", offer(**over), expect=422)
    error = company.post("/posts", offer(salaryMin=5, salaryMax=1), expect=422)["error"]
    assert "salaryMax" in error["fields"]


def test_search_filters_and_pagination(world):
    company, me = world.company(name="Énergie du Kouilou"), world.personal()
    a = company.post("/posts", offer(title="Électricien", skills=["Câblage"], salaryMin=100000, salaryMax=150000))
    b = company.post("/posts", offer(title="Comptable", city="Brazzaville", contract="CDD", location="Bacongo",
                                     salaryMin=None, salaryMax=None, skills=["Sage"]))
    c = me.post("/posts", job_request())

    def found(query):
        return {p["id"] for p in world.anonymous.get(f"/posts?{query}")["items"]}

    assert found("q=electricien") == {a["id"]}  # sans accent ni majuscule
    assert found("q=cablage kouilou") == {a["id"]}  # compétence + nom d'entreprise
    assert found("q=100%25") == set()
    assert found("type=request") == {c["id"]}
    assert found("kind=companyOffer&city=Brazzaville") == {b["id"]}
    assert found("contract=CDD&location=bacon") == {b["id"]}
    assert found("salaryMin=120000") == {a["id"]}
    assert found("salaryMin=200000") == set()
    assert found("salaryMax=90000") == set()
    assert found(f"companyId={company.user['company']['id']}") == {a["id"], b["id"]}
    page = world.anonymous.get("/posts?pageSize=2&page=2")
    assert (page["total"], page["pages"], len(page["items"])) == (3, 2, 1)
    me.post(f"/posts/{b['id']}/view", expect=204)
    company.post(f"/posts/{b['id']}/view", expect=204)  # l'auteur ne compte pas
    top = world.anonymous.get("/posts?sort=popular")["items"][0]
    assert top["id"] == b["id"] and top["views"] == 1
    world.anonymous.get("/posts?pageSize=1000", expect=422)


def test_favorites_likes_comments(world):
    company, me = world.company(), world.personal()
    post = company.post("/posts", offer())
    path = f"/posts/{post['id']}"
    for _ in range(2):
        me.put(f"{path}/favorite", expect=204)
    assert me.get("/favorites")["total"] == 1
    company.put(f"{path}/favorite", expect=403)
    company.get("/favorites", expect=403)
    me.delete(f"{path}/favorite", expect=204)
    assert me.get("/favorites")["total"] == 0

    assert me.put(f"{path}/like")["likesCount"] == 1
    assert me.put(f"{path}/like")["likesCount"] == 1
    me.delete(f"{path}/like")
    me.put(f"{path}/like")
    comment = me.post(f"{path}/comments", {"text": "Quels horaires ?"})
    types = [n["type"] for n in company.get("/notifications")["items"]]
    assert types.count("interaction") == 1 and types.count("comment") == 1
    assert world.anonymous.get(f"{path}/comments")["items"][0]["text"] == "Quels horaires ?"
    company.delete(f"/comments/{comment['id']}", expect=403)
    me.delete(f"/comments/{comment['id']}", expect=204)


def test_notifications_and_preferences(world):
    me, silent, away = world.personal(), world.personal(), world.personal(city="Oyo")
    silent.put("/users/me/notification-preferences", {"preferences": {"offer": False}})
    company = world.company()
    company.post("/posts", offer())

    def offers_of(account):
        return [n for n in account.get("/notifications")["items"] if n["type"] == "offer"]

    assert len(offers_of(me)) == 1 and not offers_of(silent) and not offers_of(away)
    note = offers_of(me)[0]
    assert note["category"] == "offer" and note["route"].startswith("/post/") and not note["read"]
    unread = me.get("/notifications/unread-count")["unread"]
    assert me.post(f"/notifications/{note['id']}/read")["unread"] == unread - 1
    silent.post(f"/notifications/{note['id']}/read", expect=404)
    silent.delete(f"/notifications/{note['id']}", expect=404)
    assert me.post("/notifications/read-all")["unread"] == 0
    me.delete(f"/notifications/{note['id']}", expect=204)
    assert not offers_of(me)


def test_deleting_a_cv_removes_it_from_public_requests(world):
    me, reader = world.personal(), world.personal()
    cv = me.upload("cv")
    post = me.post("/posts", job_request(cvFileId=int(cv["id"])))
    reader.get(cv["url"])
    world.anonymous.get(cv["url"], expect=404)  # réservé aux membres connectés
    me.upload("cv", "nouveau.pdf")
    reader.get(cv["url"])  # la demande publiée garde la version jointe
    other = me.upload("attachment")
    body = {k: v for k, v in job_request().items() if k != "type"}
    me.put(f"/posts/{post['id']}", {**body, "cvFileId": int(other["id"])})
    me.delete(f"/files/{other['id']}", expect=204)
    assert reader.get(f"/posts/{post['id']}")["cv"] is None
    reader.get(other["url"], expect=404)
