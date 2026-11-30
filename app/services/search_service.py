from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import (
    Clinic, ClinicEmployment, ClinicService, ClinicTransit, Counselor,
    CounselorLanguage, CounselorSpecialty, CounselorTargetAudience,
)


def search_counselor_clinics(
    *, station_id=None, language_id=None, service_type_id=None,
    specialty_id=None, target_audience_id=None,
):
    statement = (
        select(Counselor, Clinic)
        .select_from(ClinicEmployment)
        .join(ClinicEmployment.counselor)
        .join(ClinicEmployment.clinic)
        .options(
            selectinload(Counselor.specialty_links).joinedload(CounselorSpecialty.specialty),
            selectinload(Counselor.language_links).joinedload(CounselorLanguage.language),
            selectinload(Counselor.target_audience_links).joinedload(
                CounselorTargetAudience.target_audience
            ),
            selectinload(Clinic.service_links).joinedload(ClinicService.service_type),
            selectinload(Clinic.transit_links).joinedload(ClinicTransit.transit_station),
        )
    )
    # Each EXISTS is correlated to the counselor or clinic of this employment.
    filters = (
        (station_id, Clinic.transit_links, ClinicTransit.transit_station_id),
        (language_id, Counselor.language_links, CounselorLanguage.language_id),
        (service_type_id, Clinic.service_links, ClinicService.service_type_id),
        (specialty_id, Counselor.specialty_links, CounselorSpecialty.specialty_id),
        (target_audience_id, Counselor.target_audience_links,
         CounselorTargetAudience.target_audience_id),
    )
    for ids, relationship, column in filters:
        if ids:
            # IN is OR within one category; successive WHERE clauses are AND.
            statement = statement.where(relationship.any(column.in_(ids)))

    return db.session.execute(statement.order_by(Counselor.id, Clinic.id)).all()
