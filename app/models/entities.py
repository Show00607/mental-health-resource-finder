from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.ext.associationproxy import association_proxy
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class Counselor(db.Model):
    __tablename__ = "counselors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    gender: Mapped[str | None] = mapped_column(String(20))
    license_type: Mapped[str] = mapped_column(String(50), nullable=False)
    license_number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)

    clinic_employments: Mapped[list["ClinicEmployment"]] = relationship(
        back_populates="counselor", cascade="all, delete-orphan"
    )
    specialty_links: Mapped[list["CounselorSpecialty"]] = relationship(
        back_populates="counselor", cascade="all, delete-orphan"
    )
    language_links: Mapped[list["CounselorLanguage"]] = relationship(
        back_populates="counselor", cascade="all, delete-orphan"
    )
    target_audience_links: Mapped[list["CounselorTargetAudience"]] = relationship(
        back_populates="counselor", cascade="all, delete-orphan"
    )

    clinics = association_proxy("clinic_employments", "clinic")
    specialties = association_proxy("specialty_links", "specialty")
    languages = association_proxy("language_links", "language")
    target_audiences = association_proxy("target_audience_links", "target_audience")


class Clinic(db.Model):
    __tablename__ = "clinics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    website: Mapped[str | None] = mapped_column(Text)
    district: Mapped[str] = mapped_column(String(20), nullable=False)

    employee_links: Mapped[list["ClinicEmployment"]] = relationship(
        back_populates="clinic", cascade="all, delete-orphan"
    )
    transit_links: Mapped[list["ClinicTransit"]] = relationship(
        back_populates="clinic", cascade="all, delete-orphan"
    )
    service_links: Mapped[list["ClinicService"]] = relationship(
        back_populates="clinic", cascade="all, delete-orphan"
    )

    counselors = association_proxy("employee_links", "counselor")
    transit_stations = association_proxy("transit_links", "transit_station")
    service_types = association_proxy("service_links", "service_type")


class TransitStation(db.Model):
    __tablename__ = "transit_stations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    clinic_links: Mapped[list["ClinicTransit"]] = relationship(back_populates="transit_station")


class Language(db.Model):
    __tablename__ = "languages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    counselor_links: Mapped[list["CounselorLanguage"]] = relationship(back_populates="language")


class ServiceType(db.Model):
    __tablename__ = "service_types"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    clinic_links: Mapped[list["ClinicService"]] = relationship(back_populates="service_type")


class Specialty(db.Model):
    __tablename__ = "specialties"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    counselor_links: Mapped[list["CounselorSpecialty"]] = relationship(back_populates="specialty")


class TargetAudience(db.Model):
    __tablename__ = "target_audiences"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    counselor_links: Mapped[list["CounselorTargetAudience"]] = relationship(
        back_populates="target_audience"
    )


class ClinicEmployment(db.Model):
    __tablename__ = "clinic_employments"
    __table_args__ = (UniqueConstraint("clinic_id", "counselor_id", name="uq_clinic_counselor"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False)
    counselor_id: Mapped[int] = mapped_column(
        ForeignKey("counselors.id", ondelete="CASCADE"), nullable=False
    )
    clinic: Mapped[Clinic] = relationship(back_populates="employee_links")
    counselor: Mapped[Counselor] = relationship(back_populates="clinic_employments")


class CounselorSpecialty(db.Model):
    __tablename__ = "counselor_specialties"
    __table_args__ = (UniqueConstraint("counselor_id", "specialty_id", name="uq_counselor_specialty"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    counselor_id: Mapped[int] = mapped_column(ForeignKey("counselors.id", ondelete="CASCADE"), nullable=False)
    specialty_id: Mapped[int] = mapped_column(ForeignKey("specialties.id", ondelete="CASCADE"), nullable=False)
    counselor: Mapped[Counselor] = relationship(back_populates="specialty_links")
    specialty: Mapped[Specialty] = relationship(back_populates="counselor_links")


class ClinicTransit(db.Model):
    __tablename__ = "clinic_transit"
    __table_args__ = (
        UniqueConstraint("clinic_id", "transit_station_id", name="uq_clinic_transit"),
        CheckConstraint("walking_minutes >= 0", name="ck_walking_minutes_nonnegative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False)
    transit_station_id: Mapped[int] = mapped_column(
        ForeignKey("transit_stations.id", ondelete="CASCADE"), nullable=False
    )
    walking_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    clinic: Mapped[Clinic] = relationship(back_populates="transit_links")
    transit_station: Mapped[TransitStation] = relationship(back_populates="clinic_links")


class CounselorLanguage(db.Model):
    __tablename__ = "counselor_languages"
    __table_args__ = (UniqueConstraint("counselor_id", "language_id", name="uq_counselor_language"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    counselor_id: Mapped[int] = mapped_column(ForeignKey("counselors.id", ondelete="CASCADE"), nullable=False)
    language_id: Mapped[int] = mapped_column(ForeignKey("languages.id", ondelete="CASCADE"), nullable=False)
    counselor: Mapped[Counselor] = relationship(back_populates="language_links")
    language: Mapped[Language] = relationship(back_populates="counselor_links")


class ClinicService(db.Model):
    __tablename__ = "clinic_services"
    __table_args__ = (UniqueConstraint("clinic_id", "service_type_id", name="uq_clinic_service"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clinic_id: Mapped[int] = mapped_column(ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False)
    service_type_id: Mapped[int] = mapped_column(ForeignKey("service_types.id", ondelete="CASCADE"), nullable=False)
    clinic: Mapped[Clinic] = relationship(back_populates="service_links")
    service_type: Mapped[ServiceType] = relationship(back_populates="clinic_links")


class CounselorTargetAudience(db.Model):
    __tablename__ = "counselor_target_audiences"
    __table_args__ = (
        UniqueConstraint("counselor_id", "target_audience_id", name="uq_counselor_target_audience"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    counselor_id: Mapped[int] = mapped_column(ForeignKey("counselors.id", ondelete="CASCADE"), nullable=False)
    target_audience_id: Mapped[int] = mapped_column(
        ForeignKey("target_audiences.id", ondelete="CASCADE"), nullable=False
    )
    counselor: Mapped[Counselor] = relationship(back_populates="target_audience_links")
    target_audience: Mapped[TargetAudience] = relationship(back_populates="counselor_links")
