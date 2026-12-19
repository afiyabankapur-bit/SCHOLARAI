import io
import os
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient


def run_tests():
    from app.core.config import DEMO_MODE
    if not DEMO_MODE:
        raise RuntimeError("The smoke suite requires an isolated demo process.")
    from app.main import app

    with TestClient(app) as client:
        h = client.get("/api/health")
        print("HEALTH:", h.status_code, h.json())
        assert h.status_code == 200

        # 1. Login as demo student
        stu_login = client.post(
            "/api/auth/login",
            json={"email": "ananya.student@scholarai.in", "password": "Student@123"},
        )
        assert stu_login.status_code == 200, stu_login.text
        stu_token = stu_login.json()["access_token"]
        stu_headers = {"Authorization": f"Bearer {stu_token}"}

        # 2. Profile read & update
        prof_get = client.get("/api/profile", headers=stu_headers)
        assert prof_get.status_code == 200
        print("PROFILE COMPLETION:", prof_get.json()["completion_percentage"])

        # 3. Scholarships catalog & save toggle
        sch = client.get("/api/scholarships")
        assert sch.status_code == 200
        assert len(sch.json()["items"]) >= 18
        first_id = sch.json()["items"][0]["id"]
        save_res = client.post(f"/api/scholarships/{first_id}/save", headers=stu_headers)
        assert save_res.status_code == 200

        # 4. AI Eligibility Prediction Engine
        rec = client.get("/api/recommendations/predict", headers=stu_headers)
        assert rec.status_code == 200, rec.text
        rdata = rec.json()
        print(
            "RECOMMENDATIONS:",
            len(rdata["eligible"]),
            "eligible,",
            len(rdata["possibly_eligible"]),
            "possible,",
            len(rdata["not_eligible"]),
            "not eligible",
        )
        assert len(rdata["eligible"]) > 0
        assert "disclaimer" in rdata

        # 5. Document Verification (PNG upload)
        img = Image.new("RGB", (700, 500), color=(250, 248, 240))
        draw = ImageDraw.Draw(img)
        draw.text((40, 40), "GOVERNMENT OF KARNATAKA INCOME CERTIFICATE", fill=(20, 20, 20))
        draw.text(
            (40, 90),
            "Name: Ananya Nair | Annual Income: Rs 240000 | Cert No: RD00382910",
            fill=(20, 20, 20),
        )
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        doc = client.post(
            "/api/documents/verify",
            headers=stu_headers,
            data={"document_type": "income_certificate", "ephemeral": "true"},
            files={"file": ("income_cert.png", buf, "image/png")},
        )
        assert doc.status_code == 200, doc.text
        doc_json = doc.json()
        print("DOC VERIFY:", doc_json["status"], doc_json["anomaly_score"], doc_json["ocr_engine"])

        # Cleanup uploaded doc record
        client.delete(f"/api/documents/{doc_json['id']}", headers=stu_headers)

        # 6. Application Tracker
        app_res = client.post(
            "/api/applications",
            headers=stu_headers,
            json={
                "scholarship_id": first_id,
                "status": "Submitted",
                "application_date": "2026-12-18",
                "application_reference": "NSP-TEST-9912",
                "notes": "E2E test submission",
            },
        )
        assert app_res.status_code == 200, app_res.text

        # 7. Notifications
        notif = client.get("/api/notifications", headers=stu_headers)
        assert notif.status_code == 200
        print("NOTIFICATIONS COUNT:", len(notif.json()["items"]))

        # 8. ScholarBot
        bot = client.post(
            "/api/chatbot/ask",
            headers=stu_headers,
            json={"message": "Which scholarships am I eligible for?", "use_profile_context": True},
        )
        assert bot.status_code == 200, bot.text
        print("SCHOLARBOT:", bot.json()["provider"], len(bot.json()["reply"]))

        # 9. Role protection check (student denied 403)
        denied = client.get("/api/admin/overview", headers=stu_headers)
        assert denied.status_code == 403

        # 10. Admin login & overview
        adm = client.post(
            "/api/auth/login",
            json={"email": "admin@scholarai.in", "password": "Admin@123"},
        )
        assert adm.status_code == 200, adm.text
        adm_headers = {"Authorization": f"Bearer {adm.json()['access_token']}"}
        ov = client.get("/api/admin/overview", headers=adm_headers)
        assert ov.status_code == 200, ov.text
        print("ADMIN OVERVIEW:", ov.json())

        print("ALL_E2E_BACKEND_TESTS_PASSED")


if __name__ == "__main__":
    os.environ["SCHOLARAI_MODE"] = "demo"
    run_tests()
