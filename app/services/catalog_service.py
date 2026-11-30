from sqlalchemy import select
from sqlalchemy.orm import selectinload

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


def list_languages():
    statement = select(Language).order_by(Language.id)
    return db.session.scalars(statement).all()


def _list_catalog(model):
    return db.session.scalars(select(model).order_by(model.id)).all()


def list_specialties():
    return _list_catalog(Specialty)


def list_service_types():
    return _list_catalog(ServiceType)


def list_target_audiences():
    return _list_catalog(TargetAudience)


def list_stations():
    return _list_catalog(TransitStation)


def list_counselors():
    statement = select(Counselor).options(
        selectinload(Counselor.clinic_employments).selectinload(ClinicEmployment.clinic),
        selectinload(Counselor.specialty_links).selectinload(CounselorSpecialty.specialty),
        selectinload(Counselor.language_links).selectinload(CounselorLanguage.language),
        selectinload(Counselor.target_audience_links).selectinload(
            CounselorTargetAudience.target_audience
        ),
    )
    return db.session.scalars(statement).all()


def list_clinics():
    statement = select(Clinic).options(
        selectinload(Clinic.employee_links).selectinload(ClinicEmployment.counselor),
        selectinload(Clinic.service_links).selectinload(ClinicService.service_type),
        selectinload(Clinic.transit_links).selectinload(ClinicTransit.transit_station),
    )
    return db.session.scalars(statement).all()
