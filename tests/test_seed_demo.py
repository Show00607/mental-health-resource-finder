from pathlib import Path

from sqlalchemy import func, select

from app import create_app
from app.commands import seed_demo_data
from app.extensions import db
from app.models import (
    Clinic,
    ClinicEmployment,
    ClinicService,
    ClinicTransit,
    Counselor,
    CounselorLanguage,
    CounselorSpecialty,
    CounselorTargetAudience,
    Language,
    ServiceType,
    Specialty,
    TargetAudience,
    TransitStation,
)


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    SOURCE_IMAGE_NAME = "123.jpg"


def _count(model):
    return db.session.scalar(select(func.count()).select_from(model))


def test_seed_demo_is_idempotent_and_creates_all_relationships():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()
        seed_demo_data()

        expected_counts = {
            Counselor: 5,
            Clinic: 3,
            TransitStation: 5,
            Language: 4,
            Specialty: 6,
            ServiceType: 5,
            TargetAudience: 5,
            ClinicEmployment: 8,
            CounselorSpecialty: 11,
            ClinicTransit: 6,
            CounselorLanguage: 11,
            ClinicService: 10,
            CounselorTargetAudience: 11,
        }
        assert {model: _count(model) for model in expected_counts} == expected_counts

        seed_demo_data()
        assert {model: _count(model) for model in expected_counts} == expected_counts


def test_seed_demo_cli_and_api_payloads():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()

    result = app.test_cli_runner().invoke(args=["seed-demo"])
    assert result.exit_code == 0
    assert "Demo data seeded successfully." in result.output

    with app.test_client() as client:
        counselors = client.get("/api/counselors")
        clinics = client.get("/api/clinics")

    assert counselors.status_code == 200
    assert len(counselors.get_json()["data"]) == 5
    assert counselors.get_json()["data"][0]["specialties"]
    assert clinics.status_code == 200
    assert len(clinics.get_json()["data"]) == 3
    assert clinics.get_json()["data"][0]["transit"]
