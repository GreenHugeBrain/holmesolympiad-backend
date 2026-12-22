import hashlib
import hmac
import io
import json

from helpers import bearer
from PIL import Image

API = "/api/v1"
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
MULTI = "multipart/form-data"


def png():
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(buf, "PNG")
    buf.seek(0)
    return buf


def test_full_olympiad_flow(client, student, admin_headers):
    H = bearer(student["access_token"])
    pid, ref = student["participant"]["id"], student["payment"]["reference"]
    assert student["payment"]["status"] == "pending" and student["participant"]["code"] is None

    paid = client.post(f"{API}/payments/mock/{ref}/complete", headers=H)
    assert paid.status_code == 200 and paid.get_json()["participant"]["code"] == "HO-0101"

    up = client.post(f"{API}/admin/participants/{pid}/submission", headers=admin_headers,
                     data={"files": (io.BytesIO(PDF), "x.pdf")}, content_type=MULTI)
    assert up.status_code == 200 and up.get_json()["has_scan"] is True
    graded = client.put(f"{API}/admin/participants/{pid}/grade", headers=admin_headers,
                        json={"score": 87, "comment": "Great"})
    assert graded.get_json()["score"] == 87

    assert client.get(f"{API}/me/result", headers=H).get_json()["available"] is False  # not published yet
    assert client.get(f"{API}/me/result/file", headers=H).status_code == 404
    client.put(f"{API}/admin/settings", json={"results_published": True}, headers=admin_headers)

    res = client.get(f"{API}/me/result", headers=H).get_json()
    assert res["available"] and res["score"] == 87 and res["has_file"]
    f = client.get(f"{API}/me/result/file", headers=H)
    assert f.status_code == 200 and f.data.startswith(b"%PDF")

    lst = client.get(f"{API}/admin/participants?paid=true&q=nino", headers=admin_headers).get_json()
    assert lst["total"] == 1 and lst["items"][0]["code"] == "HO-0101"
    csv_ = client.get(f"{API}/admin/participants/export", headers=admin_headers)
    assert csv_.status_code == 200 and b"HO-0101" in csv_.data


def test_webhook_signature_and_idempotency(client, student):
    body = json.dumps({"reference": student["payment"]["reference"], "status": "paid"}).encode()
    url = f"{API}/payments/webhook/mock"
    hdr = {"Content-Type": "application/json"}
    assert client.post(url, data=body, headers={**hdr, "X-Signature": "bad"}).status_code == 401
    sig = hmac.new(b"change-me", body, hashlib.sha256).hexdigest()
    assert client.post(url, data=body, headers={**hdr, "X-Signature": sig}).status_code == 200
    assert client.post(url, data=body, headers={**hdr, "X-Signature": sig}).status_code == 200
    me = client.get(f"{API}/auth/me", headers=bearer(student["access_token"])).get_json()
    assert me["participant"]["is_paid"] and me["participant"]["code"] == "HO-0101"


def test_bulk_upload_merges_images(client, student, admin_headers):
    client.post(f"{API}/payments/mock/{student['payment']['reference']}/complete", headers=bearer(student["access_token"]))
    data = {"files": [(png(), "HO-0101_1.png"), (png(), "HO-0101_2.png"), (png(), "HO-9999.png"), (io.BytesIO(b"x"), "notes.txt")]}
    r = client.post(f"{API}/admin/submissions/bulk", headers=admin_headers, data=data, content_type=MULTI)
    body = r.get_json()
    assert r.status_code == 200 and body["matched"] == ["HO-0101"]
    assert sorted(body["unmatched"]) == ["HO-9999.png", "notes.txt"]
    bad = client.post(f"{API}/admin/participants/{student['participant']['id']}/submission", headers=admin_headers,
                      data={"files": (io.BytesIO(b"not an image"), "a.png")}, content_type=MULTI)
    assert bad.status_code == 415
