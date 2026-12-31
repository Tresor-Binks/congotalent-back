from app.cli import create_admin
from app.database.connection import get_sessionmaker
from conftest import job_request, offer


def test_verification_cycle(world):
    admin, company = world.admin(), world.company()
    company_id = company.user["company"]["id"]
    company.post(f"/admin/companies/{company_id}/verify", expect=403)
    assert admin.post(f"/admin/companies/{company_id}/verify")["verification"] == "verified"
    assert world.anonymous.get(f"/companies/{company_id}")["verification"] == "verified"
    assert company.patch("/companies/me", {"address": "2 rue Neuve"})["verification"] == "verified"
    # Changer l'identité légale retire le badge sans rien bloquer.
    assert company.patch("/companies/me", {"rccm": "CG-NEUF"})["verification"] == "unverified"
    company.post("/posts", offer(), expect=201)
    admin.post(f"/admin/companies/{company_id}/reject", {"reason": " "}, expect=422)
    admin.post(f"/admin/companies/{company_id}/reject", {"reason": "Illisible"})
    company.upload("verification")
    assert company.get("/companies/me")["verification"] == "unverified"
    public = world.anonymous.get(f"/companies/{company_id}")
    assert "rccm" not in public and "documents" not in public


def test_moderation_and_reports(world):
    admin, company, reader = world.admin(), world.company(), world.personal()
    post = company.post("/posts", offer())
    path = f"/posts/{post['id']}"
    reader.post(f"{path}/reports", {"reason": "Offre suspecte"})
    reader.post(f"{path}/reports", {"reason": "Offre suspecte"}, expect=409)
    company.post(f"{path}/reports", {"reason": "Offre suspecte"}, expect=403)
    # Un signalement ne masque rien tout seul.
    assert world.anonymous.get("/posts")["total"] == 1
    assert admin.get("/admin/reports")["total"] == 1
    assert admin.get("/admin/posts?reported=true")["total"] == 1

    admin.post(f"/admin{path}/hide", {"reason": "Informations fausses"})
    assert world.anonymous.get("/posts")["total"] == 0
    reader.get(path, expect=404)
    mine = company.get(path)
    assert mine["status"] == "hidden" and mine["publicationStatus"] == "active"
    assert mine["moderationReason"] == "Informations fausses"
    body = {k: v for k, v in offer().items() if k != "type"}
    assert company.put(path, body)["status"] == "hidden"  # modifier ne lève pas le masquage
    assert company.get("/posts/mine?status=hidden")["total"] == 1
    admin.post(f"/admin{path}/restore")
    assert world.anonymous.get("/posts")["total"] == 1

    admin.post(f"/admin{path}/dismiss-reports", expect=204)
    assert admin.get("/admin/reports")["total"] == 0
    reader.post(f"{path}/reports", {"reason": "Autre motif"})
    admin.delete(f"/admin{path}", expect=204)
    company.get(path, expect=404)
    assert company.get("/notifications")["items"][0]["title"] == "Publication supprimée"
    assert admin.get("/admin/activity?adminOnly=true")["total"] >= 4


def test_admin_limits_lists_and_stats(world):
    admin, company, person = world.admin(), world.company(), world.personal()
    post = company.post("/posts", offer())
    person.post("/posts", job_request())
    person.post(f"/posts/{post['id']}/applications", {})

    # L'administrateur supervise : il ne publie pas, ne postule pas, ne traite pas.
    admin.post("/posts", offer(), expect=403)
    admin.post(f"/posts/{post['id']}/applications", {}, expect=403)
    application = admin.get("/admin/applications")["items"][0]
    admin.patch(f"/applications/{application['id']}/status", {"status": "accepted"}, expect=403)
    admin.post(f"/admin/users/{admin.id}/suspend", {"reason": "x"}, expect=403)
    admin.delete(f"/admin/users/{admin.id}", expect=403)

    stats = admin.get("/admin/stats?period=7")
    assert stats["users"]["total"] == 2 and stats["posts"]["total"] == 2
    assert stats["posts"]["companyOffers"] == 1 and stats["posts"]["requests"] == 1
    assert stats["applications"]["pending"] == 1
    assert len(stats["signupsOverTime"]) == 7 and sum(p["value"] for p in stats["signupsOverTime"]) == 2
    mine = company.get("/companies/me/stats?period=all")
    assert mine["offers"]["active"] == 1 and mine["applications"]["total"] == 1
    assert sum(p["value"] for p in mine["applicationsOverTime"]) == 1
    person.get("/companies/me/stats", expect=403)
    assert admin.get("/admin/users?role=company")["total"] == 1
    assert admin.get("/admin/companies?verification=unverified")["total"] == 1

    admin.put("/admin/reference/city", {"values": ["Pointe-Noire", "Impfondo"]})
    assert world.anonymous.get("/reference")["cities"] == ["Pointe-Noire", "Impfondo"]
    world.company(city="Impfondo")
    person.request("PUT", "/admin/reference/city", expect=403, json={"values": ["X"]})

    admin.delete(f"/admin/users/{company.id}", expect=204)
    assert world.anonymous.get("/posts")["total"] == 1
    assert person.get("/applications/mine")["total"] == 0


def test_admin_creation(world):
    with get_sessionmaker()() as db:
        assert create_admin(db, "admin@congotalent.cg", "Administrateur2027!") is True
        assert create_admin(db, "admin@congotalent.cg", "Administrateur2027!") is False


def test_deleting_a_person_with_history(world):
    admin, company, me = world.admin(), world.company(), world.personal()
    post = company.post("/posts", offer())
    cv = me.upload("cv")
    me.post("/posts", job_request(cvFileId=int(cv["id"])))
    me.post(f"/posts/{post['id']}/applications", {"cvFileId": int(cv["id"])})
    me.post(f"/posts/{post['id']}/comments", {"text": "Bonjour"})
    me.put(f"/posts/{post['id']}/like")
    admin.delete(f"/admin/users/{me.id}", expect=204)
    assert company.get("/applications/received")["total"] == 0
    assert world.anonymous.get("/posts")["total"] == 1
    company.get(cv["url"], expect=404)
    me.get("/auth/me", expect=401)
