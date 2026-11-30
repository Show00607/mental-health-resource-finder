from flasgger import swag_from
from flask import Blueprint, request, send_file

from app.controllers.swagger_specs import SEARCH_PARAMETERS, catalog_list_spec, search_spec
from app.services import catalog_service, search_service
from app.services.image_service import get_source_image_path
from app.views.api_view import clinic_payload, collection_response, counselor_payload, error_response
from app.views.api_view import catalog_response, languages_response, search_response


api = Blueprint("api", __name__)


@api.get("/searchbar")
@swag_from(search_spec())
def searchbar():
    filters = {}
    for name in SEARCH_PARAMETERS:
        values = request.args.getlist(name)
        if not values:
            continue
        ids = []
        for raw in values:
            try:
                if not raw.isascii() or not raw.isdecimal():
                    raise ValueError
                value = int(raw)
                if value <= 0:
                    raise ValueError
            except ValueError:
                return error_response(f"{name} must be a positive integer", 400)
            ids.append(value)
        filters[name] = list(dict.fromkeys(ids))
    return search_response(search_service.search_counselor_clinics(**filters))


@api.get("/health")
def health():
    return {"status": "ok"}


@api.get("/counselors")
def counselors():
    return collection_response(catalog_service.list_counselors(), counselor_payload)


@api.get("/languages")
def languages():
    """取得語言清單
    從 languages 資料表取得語言，依 id 遞增排列；沒有資料時回傳空陣列 []。
    ---
    tags:
      - Languages
    produces:
      - application/json
    responses:
      200:
        description: 成功取得語言清單，沒有資料時回傳空陣列 []。
        schema:
          type: array
          items:
            type: object
            required:
              - id
              - name
            properties:
              id:
                type: integer
              name:
                type: string
        examples:
          application/json:
            - id: 1
              name: 中文
            - id: 2
              name: 英文
    """
    return languages_response(catalog_service.list_languages())


@api.get("/specialties")
@swag_from(catalog_list_spec("Specialties", "取得專長清單", "specialties"))
def specialties():
    return catalog_response(catalog_service.list_specialties())


@api.get("/service-types")
@swag_from(catalog_list_spec("Service types", "取得服務類型清單", "service_types"))
def service_types():
    return catalog_response(catalog_service.list_service_types())


@api.get("/target-audiences")
@swag_from(catalog_list_spec("Target audiences", "取得服務對象清單", "target_audiences"))
def target_audiences():
    return catalog_response(catalog_service.list_target_audiences())


@api.get("/stations")
@swag_from(catalog_list_spec("Stations", "取得站點清單", "transit_stations"))
def stations():
    return catalog_response(catalog_service.list_stations())


@api.get("/clinics")
def clinics():
    return collection_response(catalog_service.list_clinics(), clinic_payload)


@api.get("/images/123")
def source_image():
    try:
        return send_file(get_source_image_path(), mimetype="image/jpeg", conditional=True)
    except FileNotFoundError:
        return error_response("123.jpg not found", 404)
