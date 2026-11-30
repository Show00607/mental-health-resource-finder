from flask import jsonify


def catalog_payload(item):
    return {"id": item.id, "name": item.name}


def serialize_named_entities(items):
    by_id = {item.id: item for item in items}
    return [catalog_payload(by_id[key]) for key in sorted(by_id)]


def serialize_counselor(counselor):
    return {
        **catalog_payload(counselor),
        "gender": counselor.gender,
        "license_type": counselor.license_type,
        "license_number": counselor.license_number,
        "specialties": serialize_named_entities(link.specialty for link in counselor.specialty_links),
        "target_audiences": serialize_named_entities(
            link.target_audience for link in counselor.target_audience_links
        ),
        "languages": serialize_named_entities(link.language for link in counselor.language_links),
    }


def serialize_station_transport(link):
    return {**catalog_payload(link.transit_station), "walking_minutes": link.walking_minutes}


def serialize_clinic(clinic):
    stations = {link.transit_station_id: link for link in clinic.transit_links}
    return {
        **catalog_payload(clinic),
        "district": clinic.district,
        "address": clinic.address,
        "phone": clinic.phone,
        "website": clinic.website,
        "service_types": serialize_named_entities(link.service_type for link in clinic.service_links),
        "stations": [serialize_station_transport(stations[key]) for key in sorted(stations)],
    }


def search_response(results):
    return jsonify([
        {"counselor": serialize_counselor(counselor), "clinic": serialize_clinic(clinic)}
        for counselor, clinic in results
    ]), 200


def catalog_response(items):
    return jsonify([catalog_payload(item) for item in items]), 200


def language_payload(language):
    return catalog_payload(language)


def languages_response(languages):
    return catalog_response(languages)


def counselor_payload(counselor):
    return {
        "id": counselor.id,
        "name": counselor.name,
        "gender": counselor.gender,
        "license_type": counselor.license_type,
        "license_number": counselor.license_number,
        "clinics": [{"id": item.clinic.id, "name": item.clinic.name} for item in counselor.clinic_employments],
        "specialties": [{"id": item.specialty.id, "name": item.specialty.name} for item in counselor.specialty_links],
        "languages": [{"id": item.language.id, "name": item.language.name} for item in counselor.language_links],
        "target_audiences": [
            {"id": item.target_audience.id, "name": item.target_audience.name}
            for item in counselor.target_audience_links
        ],
    }


def clinic_payload(clinic):
    return {
        "id": clinic.id,
        "name": clinic.name,
        "address": clinic.address,
        "phone": clinic.phone,
        "website": clinic.website,
        "district": clinic.district,
        "counselors": [{"id": item.counselor.id, "name": item.counselor.name} for item in clinic.employee_links],
        "service_types": [{"id": item.service_type.id, "name": item.service_type.name} for item in clinic.service_links],
        "transit": [
            {
                "id": item.transit_station.id,
                "name": item.transit_station.name,
                "walking_minutes": item.walking_minutes,
            }
            for item in clinic.transit_links
        ],
    }


def collection_response(items, serializer):
    return jsonify({"data": [serializer(item) for item in items]})


def error_response(message, status_code):
    return jsonify({"error": message}), status_code
