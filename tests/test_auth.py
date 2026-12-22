from helpers import REG, bearer

API = "/api/v1"


def test_validation_duplicates_and_login(client, student):
    r = client.post(f"{API}/auth/register", json=dict(REG, email="a@b.ge", age=3))
    assert r.status_code == 422 and r.get_json()["error"]["code"] == "validation_error"
    assert client.post(f"{API}/auth/register", json=REG).status_code == 409
    assert client.post(f"{API}/auth/login", json={"email": REG["email"], "password": "nope"}).status_code == 401
    ok = client.post(f"{API}/auth/login", json={"email": REG["email"].upper(), "password": REG["password"]})
    assert ok.status_code == 200
    refreshed = client.post(f"{API}/auth/refresh", headers=bearer(ok.get_json()["refresh_token"]))
    assert refreshed.status_code == 200 and "access_token" in refreshed.get_json()


def test_auth_required_and_roles(client, student):
    r = client.get(f"{API}/auth/me")
    assert r.status_code == 401 and r.get_json()["error"]["code"] == "unauthorized"
    assert client.get(f"{API}/admin/participants", headers=bearer(student["access_token"])).status_code == 403
    assert client.get(f"{API}/nope").get_json()["error"]["code"] == "not_found"
