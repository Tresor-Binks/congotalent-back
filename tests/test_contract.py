from conftest import World


def test_errors_health_and_cors(world: World):
    assert world.anonymous.get("/health") == {"status": "ok"}
    assert world.anonymous.get("/nulle-part", expect=404)["error"]["code"] == "not_found"
    response = world.http.options("/api/v1/posts", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    post = world.personal().post("/posts", {
        "type": "request", "title": "t", "description": "d", "sector": "Santé", "city": "Oyo",
        "contract": "CDI", "experience": "Débutant", "skills": ["a"]})
    assert isinstance(post["id"], str) and post["createdAt"].endswith("Z")
