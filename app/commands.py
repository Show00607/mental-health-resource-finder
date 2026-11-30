import click
from flask import Flask
from sqlalchemy import select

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


COUNSELORS = (
    ("王怡婷", "女", "諮商心理師", "DEMO-CP-001"),
    ("陳志豪", "男", "臨床心理師", "DEMO-CP-002"),
    ("林雅雯", "女", "諮商心理師", "DEMO-CP-003"),
    ("張家豪", "男", "諮商心理師", "DEMO-CP-004"),
    ("李欣怡", "女", "臨床心理師", "DEMO-CP-005"),
)

CLINICS = (
    ("晴嶼心理諮商所", "台北市中正區晨光路 12 號 3 樓", "02-2300-1001", "中正區"),
    ("暖禾心理諮商所", "台北市大安區微風街 28 號 2 樓", "02-2700-1002", "大安區"),
    ("心森心理諮商所", "台北市中山區青葉路 56 號 5 樓", "02-2500-1003", "中山區"),
)

STATIONS = ("台北車站", "忠孝復興", "古亭", "中山", "南京復興")
LANGUAGES = ("中文", "英文", "台語", "客語")
SPECIALTIES = ("焦慮", "憂鬱", "創傷", "兒童青少年", "伴侶關係", "壓力調適")
SERVICE_TYPES = ("個別諮商", "伴侶諮商", "家庭諮商", "團體諮商", "職場諮商")
TARGET_AUDIENCES = ("兒童", "青少年", "成人", "伴侶", "家庭")


def _get_or_create(model, lookup: dict, defaults: dict | None = None):
    instance = db.session.scalar(select(model).filter_by(**lookup))
    if instance is None:
        instance = model(**lookup, **(defaults or {}))
        db.session.add(instance)
    elif defaults:
        for field, value in defaults.items():
            setattr(instance, field, value)
    return instance


def _link(model, lookup: dict, defaults: dict | None = None):
    return _get_or_create(model, lookup, defaults)


def seed_demo_data():
    counselors = {
        license_number: _get_or_create(
            Counselor,
            {"license_number": license_number},
            {"name": name, "gender": gender, "license_type": license_type},
        )
        for name, gender, license_type, license_number in COUNSELORS
    }
    clinics = {
        name: _get_or_create(
            Clinic,
            {"name": name},
            {"address": address, "phone": phone, "website": None, "district": district},
        )
        for name, address, phone, district in CLINICS
    }
    stations = {name: _get_or_create(TransitStation, {"name": name}) for name in STATIONS}
    languages = {name: _get_or_create(Language, {"name": name}) for name in LANGUAGES}
    specialties = {name: _get_or_create(Specialty, {"name": name}) for name in SPECIALTIES}
    services = {name: _get_or_create(ServiceType, {"name": name}) for name in SERVICE_TYPES}
    audiences = {name: _get_or_create(TargetAudience, {"name": name}) for name in TARGET_AUDIENCES}

    # IDs are assigned before relationship rows are looked up or created.
    db.session.flush()

    employment_map = {
        "DEMO-CP-001": ("晴嶼心理諮商所", "暖禾心理諮商所"),
        "DEMO-CP-002": ("晴嶼心理諮商所",),
        "DEMO-CP-003": ("暖禾心理諮商所", "心森心理諮商所"),
        "DEMO-CP-004": ("心森心理諮商所",),
        "DEMO-CP-005": ("晴嶼心理諮商所", "心森心理諮商所"),
    }
    specialty_map = {
        "DEMO-CP-001": ("焦慮", "壓力調適"),
        "DEMO-CP-002": ("憂鬱", "創傷"),
        "DEMO-CP-003": ("兒童青少年", "焦慮"),
        "DEMO-CP-004": ("伴侶關係", "壓力調適"),
        "DEMO-CP-005": ("創傷", "憂鬱", "伴侶關係"),
    }
    language_map = {
        "DEMO-CP-001": ("中文", "英文"),
        "DEMO-CP-002": ("中文", "台語"),
        "DEMO-CP-003": ("中文", "客語"),
        "DEMO-CP-004": ("中文", "英文", "台語"),
        "DEMO-CP-005": ("中文", "英文"),
    }
    audience_map = {
        "DEMO-CP-001": ("成人", "青少年"),
        "DEMO-CP-002": ("成人",),
        "DEMO-CP-003": ("兒童", "青少年", "家庭"),
        "DEMO-CP-004": ("伴侶", "成人"),
        "DEMO-CP-005": ("成人", "伴侶", "家庭"),
    }

    for license_number, clinic_names in employment_map.items():
        for clinic_name in clinic_names:
            _link(ClinicEmployment, {"clinic_id": clinics[clinic_name].id, "counselor_id": counselors[license_number].id})
    for license_number, names in specialty_map.items():
        for name in names:
            _link(CounselorSpecialty, {"counselor_id": counselors[license_number].id, "specialty_id": specialties[name].id})
    for license_number, names in language_map.items():
        for name in names:
            _link(CounselorLanguage, {"counselor_id": counselors[license_number].id, "language_id": languages[name].id})
    for license_number, names in audience_map.items():
        for name in names:
            _link(CounselorTargetAudience, {"counselor_id": counselors[license_number].id, "target_audience_id": audiences[name].id})

    transit_map = {
        "晴嶼心理諮商所": (("台北車站", 5), ("中山", 8)),
        "暖禾心理諮商所": (("忠孝復興", 3), ("古亭", 10)),
        "心森心理諮商所": (("南京復興", 5), ("中山", 8)),
    }
    service_map = {
        "晴嶼心理諮商所": ("個別諮商", "團體諮商", "職場諮商"),
        "暖禾心理諮商所": ("個別諮商", "伴侶諮商", "家庭諮商"),
        "心森心理諮商所": ("個別諮商", "家庭諮商", "團體諮商", "職場諮商"),
    }
    for clinic_name, transit_items in transit_map.items():
        for station_name, minutes in transit_items:
            _link(
                ClinicTransit,
                {"clinic_id": clinics[clinic_name].id, "transit_station_id": stations[station_name].id},
                {"walking_minutes": minutes},
            )
    for clinic_name, service_names in service_map.items():
        for service_name in service_names:
            _link(ClinicService, {"clinic_id": clinics[clinic_name].id, "service_type_id": services[service_name].id})

    db.session.commit()


def register_commands(app: Flask):
    @app.cli.command("seed-demo")
    def seed_demo_command():
        """Create or refresh idempotent Traditional Chinese demo data."""
        try:
            seed_demo_data()
        except Exception:
            db.session.rollback()
            raise
        click.echo("Demo data seeded successfully.")
