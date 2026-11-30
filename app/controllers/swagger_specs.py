SEARCH_PARAMETERS = {
    "station_id": "捷運站 ID（TransitStation）",
    "language_id": "語言 ID",
    "service_type_id": "諮商所服務類型 ID",
    "specialty_id": "諮商師專長 ID",
    "target_audience_id": "諮商師服務對象 ID",
}


def search_spec():
    item_schema = {
        "type": "object",
        "required": ["id", "name"],
        "properties": {"id": {"type": "integer"}, "name": {"type": "string"}},
    }
    named_array = {"type": "array", "items": item_schema}
    counselor_properties = {
        **item_schema["properties"],
        "gender": {"type": "string", "x-nullable": True},
        "license_type": {"type": "string"},
        "license_number": {"type": "string"},
        "specialties": named_array,
        "target_audiences": named_array,
        "languages": named_array,
    }
    clinic_properties = {
        **item_schema["properties"],
        "district": {"type": "string"},
        "address": {"type": "string"},
        "phone": {"type": "string", "x-nullable": True},
        "website": {"type": "string", "x-nullable": True},
        "service_types": named_array,
        "stations": {
            "type": "array",
            "items": {
                "type": "object", "required": ["id", "name", "walking_minutes"],
                "properties": {
                    **item_schema["properties"],
                    "walking_minutes": {"type": "integer", "minimum": 0,
                                        "description": "此諮商所到此站的步行分鐘，取自 ClinicTransit。"},
                },
            },
        },
    }
    return {
        "tags": ["Search"],
        "summary": "搜尋諮商師與諮商所",
        "description": (
            "同一個 parameter 可以重複傳入多個 id，例如 /api/searchbar?station_id=1&station_id=3。"
            "同一類型內為 OR，不同類型之間為 AND。諮商所條件必須由同一任職諮商所滿足。"
            "未提供條件時回傳全部任職配對（不包含沒有任職關係的諮商師或諮商所）；"
            "依諮商師 id、諮商所 id 排序。無符合結果時回傳 []。"
        ),
        "produces": ["application/json"],
        "parameters": [
            {"name": name, "in": "query", "type": "array",
             "items": {"type": "integer", "minimum": 1}, "collectionFormat": "multi",
             "required": False, "description": description + "，可重複傳入多個正整數 ID，同類型內為 OR。"}
            for name, description in SEARCH_PARAMETERS.items()
        ],
        "responses": {
            "200": {
                "description": "搜尋成功",
                "schema": {
                    "type": "array",
                    "items": {
                        "type": "object", "required": ["counselor", "clinic"],
                        "properties": {
                            "counselor": {"type": "object", "required": list(counselor_properties),
                                          "properties": counselor_properties},
                            "clinic": {"type": "object", "required": list(clinic_properties),
                                       "properties": clinic_properties},
                        },
                    },
                },
            },
            "400": {
                "description": "query parameter 格式錯誤",
                "schema": {"type": "object", "required": ["error"],
                           "properties": {"error": {"type": "string"}}},
                "examples": {"application/json": {
                    "error": "station_id must be a positive integer",
                }},
            },
        },
    }


def catalog_list_spec(tag, summary, table):
    """Build the shared Swagger response contract for id/name catalogs."""
    return {
        "tags": [tag],
        "summary": summary,
        "description": f"從 {table} 資料表取得清單，依 id 遞增排列；沒有資料時回傳空陣列 []。",
        "produces": ["application/json"],
        "responses": {
            "200": {
                "description": "成功取得清單，沒有資料時回傳空陣列 []。",
                "schema": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["id", "name"],
                        "properties": {
                            "id": {"type": "integer"},
                            "name": {"type": "string"},
                        },
                    },
                },
            },
        },
    }
