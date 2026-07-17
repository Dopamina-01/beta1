import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)

from app import app


def test_dashboard_can_save_a_record():
    client = app.test_client()

    response = client.get("/dashboard")
    assert response.status_code == 200
    assert b"Dashboard" in response.data

    response = client.post(
        "/dashboard",
        data={
            "day_shift": "120",
            "night_shift": "80",
            "observations": "prueba inicial",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"prueba inicial" in response.data
    assert b"200" in response.data


def test_can_edit_delete_and_export_records():
    client = app.test_client()

    client.post(
        "/dashboard",
        data={
            "day_shift": "50",
            "night_shift": "30",
            "observations": "registro a editar",
        },
        follow_redirects=True,
    )

    response = client.post(
        "/historial/1/editar",
        data={
            "record_date": "2026-07-20",
            "day_shift": "70",
            "night_shift": "40",
            "observations": "registro editado",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"registro editado" in response.data

    response = client.post("/historial/1/eliminar", follow_redirects=True)
    assert response.status_code == 200
    assert b"registro editado" not in response.data

    response = client.get("/exportaciones/csv")
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("text/csv")
