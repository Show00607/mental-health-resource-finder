import pytest

from app import create_app
from app.extensions import db
from app.models import (
    Clinic, ClinicEmployment, ClinicService, ClinicTransit, Counselor,
    CounselorLanguage, CounselorSpecialty, CounselorTargetAudience,
    Language, ServiceType, Specialty, TargetAudience, TransitStation,
)


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        for model in (Language, ServiceType, Specialty, TargetAudience, TransitStation):
            db.session.add_all([model(id=i, name=f"項目{i}") for i in (1, 2, 3, 4)])
        db.session.add_all([
            Counselor(id=i, name=f"諮商師{i}", license_type="心理師", license_number=str(i))
            for i in range(1, 6)
        ])
        db.session.add_all([
            Clinic(id=i, name=f"諮商所{i}", address="台北", district="中正區")
            for i in range(1, 5)
        ])
        db.session.flush()
        # Clinic 1 satisfies both filters; 2 and 3 each satisfy only one.
        for clinic_id, station_ids, service_ids in (
            (1, [1, 2], [1, 2]), (2, [1], [2]), (3, [2], [1]),
        ):
            for station_id in station_ids:
                db.session.add(ClinicTransit(clinic_id=clinic_id,
                    transit_station_id=station_id, walking_minutes=clinic_id * 5 + station_id))
            for service_id in service_ids:
                db.session.add(ClinicService(clinic_id=clinic_id, service_type_id=service_id))
        for counselor_id, languages, specialties, audiences in (
            (1, [1, 2], [1, 2], [1, 2]),
            (2, [1], [2, 3], [1]),
            (3, [2], [1, 4], [1]),
            (4, [1], [1], [2]),
        ):
            for model, field, ids in (
                (CounselorLanguage, "language_id", languages),
                (CounselorSpecialty, "specialty_id", specialties),
                (CounselorTargetAudience, "target_audience_id", audiences),
            ):
                for item_id in ids:
                    db.session.add(model(counselor_id=counselor_id, **{field: item_id}))
        for counselor_id, clinic_id in ALL_PAIRS:
            db.session.add(ClinicEmployment(counselor_id=counselor_id, clinic_id=clinic_id))
        db.session.commit()
        yield application
        db.session.remove()
        db.drop_all()


ALL_PAIRS = [(1, 1), (1, 2), (1, 3), (2, 1), (3, 1), (4, 2), (4, 3)]


@pytest.mark.parametrize("query,expected", [
    ("", ALL_PAIRS),
    ("language_id=1", [(1, 1), (1, 2), (1, 3), (2, 1), (4, 2), (4, 3)]),
    ("specialty_id=1&language_id=1", [(1, 1), (1, 2), (1, 3), (4, 2), (4, 3)]),
    ("station_id=1&service_type_id=1", [(1, 1), (2, 1), (3, 1)]),
    ("station_id=1&language_id=1&service_type_id=1&specialty_id=1&target_audience_id=1", [(1, 1)]),
    ("specialty_id=1&station_id=1", [(1, 1), (1, 2), (3, 1), (4, 2)]),
    ("target_audience_id=2", [(1, 1), (1, 2), (1, 3), (4, 2), (4, 3)]),
    ("station_id=1&service_type_id=1&target_audience_id=2", [(1, 1)]),
    ("language_id=1&language_id=2", ALL_PAIRS),
    ("station_id=1&station_id=2&specialty_id=3", [(2, 1)]),
    ("language_id=1&language_id=2&specialty_id=3&specialty_id=4", [(2, 1), (3, 1)]),
    ("station_id=1&station_id=2&language_id=1&language_id=3&service_type_id=2&specialty_id=1&target_audience_id=2",
     [(1, 1), (1, 2), (4, 2)]),
    ("service_type_id=1&service_type_id=2&target_audience_id=1&target_audience_id=2", ALL_PAIRS),
    ("station_id=1&station_id=1&station_id=99999", [(1, 1), (1, 2), (2, 1), (3, 1), (4, 2)]),
    ("language_id=99999&language_id=99998", []),
    *[(f"{name}=99999", []) for name in (
        "station_id", "language_id", "service_type_id", "specialty_id", "target_audience_id",
    )],
])
def test_search_filters_and_unique_pairs(app, query, expected):
    response = app.test_client().get(f"/api/searchbar?{query}")
    assert response.status_code == 200
    assert response.mimetype == "application/json"
    payload = response.get_json()
    pairs = [(item["counselor"]["id"], item["clinic"]["id"]) for item in payload]
    assert pairs == expected
    assert len(pairs) == len(set(pairs))
    for item, (c, k) in zip(payload, expected):
        counselor, clinic = item["counselor"], item["clinic"]
        assert counselor["name"] == f"諮商師{c}"
        assert counselor["license_number"] == str(c)
        assert counselor["license_type"] == "心理師"
        assert counselor["gender"] is None
        assert clinic["name"] == f"諮商所{k}"
        assert clinic["district"] == "中正區"
        assert clinic["address"] == "台北"
        assert clinic["phone"] is None
        assert clinic["website"] is None
        languages, specialties, audiences = {
            1: ([1, 2], [1, 2], [1, 2]), 2: ([1], [2, 3], [1]),
            3: ([2], [1, 4], [1]), 4: ([1], [1], [2]),
        }[c]
        for field, ids in (("languages", languages), ("specialties", specialties),
                           ("target_audiences", audiences)):
            assert counselor[field] == [{"id": i, "name": f"項目{i}"} for i in ids]
        stations, services = {1: ([1, 2], [1, 2]), 2: ([1], [2]), 3: ([2], [1])}[k]
        assert clinic["service_types"] == [{"id": i, "name": f"項目{i}"} for i in services]
        assert clinic["stations"] == [
            {"id": i, "name": f"項目{i}", "walking_minutes": k * 5 + i} for i in stations
        ]


@pytest.mark.parametrize("name", [
    "station_id", "language_id", "service_type_id", "specialty_id", "target_audience_id",
])
@pytest.mark.parametrize("value", ["abc", "-1", "0", "", "1.5", "1_0"])
def test_invalid_parameters(app, name, value):
    response = app.test_client().get("/api/searchbar", query_string={name: value})
    assert response.status_code == 400
    assert response.get_json() == {"error": f"{name} must be a positive integer"}


@pytest.mark.parametrize("name", [
    "station_id", "language_id", "service_type_id", "specialty_id", "target_audience_id",
])
@pytest.mark.parametrize("value", ["abc", "-1", "0", "", "1.5"])
def test_repeated_parameter_with_invalid_value(app, name, value):
    response = app.test_client().get("/api/searchbar", query_string=[(name, "1"), (name, value)])
    assert response.status_code == 400
    assert response.get_json() == {"error": f"{name} must be a positive integer"}


def test_empty_database():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        response = application.test_client().get("/api/searchbar")
        assert response.status_code == 200
        assert response.get_json() == []
        db.session.remove()
        db.drop_all()


def test_search_swagger(app):
    response = app.test_client().get("/apispec_1.json")
    assert response.status_code == 200
    operation = response.get_json()["paths"]["/api/searchbar"]["get"]
    assert operation["tags"] == ["Search"]
    assert "AND" in operation["description"]
    assert "OR" in operation["description"]
    parameters = operation["parameters"]
    assert {p["name"] for p in parameters} == {
        "station_id", "language_id", "service_type_id", "specialty_id", "target_audience_id",
    }
    for parameter in parameters:
        assert parameter["in"] == "query"
        assert parameter["type"] == "array"
        assert parameter["items"] == {"type": "integer", "minimum": 1}
        assert parameter["collectionFormat"] == "multi"
        assert parameter["required"] is False
    responses = operation["responses"]
    assert responses["200"]["schema"]["type"] == "array"
    properties = responses["200"]["schema"]["items"]["properties"]
    for key in ("counselor", "clinic"):
        fields = properties[key]["properties"]
        assert fields["id"] == {"type": "integer"}
        assert fields["name"] == {"type": "string"}
        assert set(properties[key]["required"]) == set(fields)
    assert set(properties["counselor"]["properties"]) == {
        "id", "name", "gender", "license_type", "license_number",
        "specialties", "target_audiences", "languages",
    }
    assert set(properties["clinic"]["properties"]) == {
        "id", "name", "district", "address", "phone", "website", "service_types", "stations",
    }
    for owner, names in (("counselor", ["specialties", "target_audiences", "languages"]),
                         ("clinic", ["service_types", "stations"])):
        for name in names:
            array = properties[owner]["properties"][name]
            assert array["type"] == "array"
            assert array["items"]["properties"]["id"]["type"] == "integer"
            assert array["items"]["properties"]["name"]["type"] == "string"
    assert properties["clinic"]["properties"]["stations"]["items"]["properties"]["walking_minutes"]["type"] == "integer"
    assert responses["400"]["schema"]["properties"]["error"]["type"] == "string"


def test_twenty_results_eager_loading_and_query_free_serializer(app):
    from sqlalchemy import event
    from app.services.search_service import search_counselor_clinics
    from app.views.api_view import search_response

    for i in range(10, 30):
        db.session.add(Counselor(id=i, name=f"心理師{i}", gender="女",
                                license_type="諮商心理師", license_number=f"L{i}"))
        db.session.add(Clinic(id=i, name=f"機構{i}", district="大安區", address=f"地址{i}",
                             phone=f"02-{i}", website=f"https://example.com/{i}"))
    db.session.flush()
    for i in range(10, 30):
        db.session.add_all([
            ClinicEmployment(counselor_id=i, clinic_id=i),
            CounselorLanguage(counselor_id=i, language_id=4),
            CounselorSpecialty(counselor_id=i, specialty_id=4),
            CounselorTargetAudience(counselor_id=i, target_audience_id=4),
            ClinicService(clinic_id=i, service_type_id=4),
            ClinicTransit(clinic_id=i, transit_station_id=4, walking_minutes=i),
        ])
    db.session.commit()
    db.session.remove()  # A cold session prevents cached relationships masking N+1.
    queries = []
    def record(conn, cursor, statement, parameters, context, executemany):
        queries.append(statement)
    event.listen(db.engine, "before_cursor_execute", record)
    try:
        results = search_counselor_clinics(language_id=[4])
        assert len(results) == 20
        assert len(queries) == 6  # Main query + five collection queries.
        db.session.expunge_all()  # Serialization must work without a session.
        response, status = search_response(results)
        assert status == 200
        assert len(queries) == 6
        payload = response.get_json()
        for item in payload:
            i = item["clinic"]["id"]
            assert item["counselor"]["gender"] == "女"
            assert item["clinic"]["phone"] == f"02-{i}"
            assert item["clinic"]["website"] == f"https://example.com/{i}"
            assert item["clinic"]["stations"][0]["walking_minutes"] == i
    finally:
        event.remove(db.engine, "before_cursor_execute", record)


def test_missing_relationships_are_empty_arrays(app):
    db.session.add(ClinicEmployment(counselor_id=5, clinic_id=4))
    db.session.commit()
    payload = app.test_client().get("/api/searchbar").get_json()
    item = next(item for item in payload if item["counselor"]["id"] == 5)
    for name in ("specialties", "languages", "target_audiences"):
        assert item["counselor"][name] == []
    assert item["clinic"]["service_types"] == []
    assert item["clinic"]["stations"] == []
