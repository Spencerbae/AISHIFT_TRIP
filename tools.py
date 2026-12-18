from storage import load_data, save_data


def success(**data):
    return {"ok": True, "data": data}


def failure(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


def find(records, record_id):
    return next((record for record in records if record["id"] == record_id), None)


def valid_text(value):
    return isinstance(value, str) and bool(value.strip())


def valid_amount(value):
    return type(value) is int and value >= 0


def search_attractions(region: str, category: str | None = None) -> dict:
    """지역과 선택 분류로 관광지 목록을 조회한다.

    category는 "실내" 또는 "야외"만 쓴다. 장소 이름·운영 시간·요금 같은 정보는
    이 도구에 없으므로 문서 검색 도구로 확인한다.
    """
    if not valid_text(region):
        return failure("INVALID_INPUT", "지역(region)을 입력하세요.")
    if category is not None and not isinstance(category, str):
        return failure("INVALID_INPUT", "분류(category)는 문자열이어야 합니다.")

    region = region.strip()
    category = category.strip() if category else None  # 빈 문자열은 분류 미지정으로 처리

    attractions = [
        {
            "id": item["id"],
            "name": item["name"],
            "region": item["region"],
            "category": item["category"],
        }
        for item in load_data()["attractions"]
        if item["region"] == region
        and (category is None or item["category"] == category)
    ]
    return success(region=region, category=category,
                   count=len(attractions), attractions=attractions)


def calculate_trip_cost(transport: int, lodging: int, food: int, activity: int) -> dict:
    """교통·숙박·식비·활동 비용을 원 단위로 합산한다."""
    costs = {
        "transport": transport,
        "lodging": lodging,
        "food": food,
        "activity": activity,
    }
    invalid = [name for name, value in costs.items() if not valid_amount(value)]
    if invalid:
        return failure(
            "INVALID_INPUT",
            f"금액은 0 이상의 정수(원)여야 합니다. 잘못된 항목: {', '.join(invalid)}",
        )
    return success(**costs, total=sum(costs.values()))


def add_itinerary_item(trip_id: str, day: int, attraction_id: str) -> dict:
    """여행의 지정 일차에 관광지를 한 건 등록한다."""
    if not valid_text(trip_id):
        return failure("INVALID_INPUT", "여행 ID(trip_id)를 입력하세요.")
    if not valid_text(attraction_id):
        return failure("INVALID_INPUT", "관광지 ID(attraction_id)를 입력하세요.")
    if type(day) is not int:  # bool·실수·문자열 거부
        return failure("INVALID_INPUT", "일차(day)는 정수여야 합니다.")

    trip_id = trip_id.strip()
    attraction_id = attraction_id.strip()
    data = load_data()

    trip = find(data["trips"], trip_id)
    if trip is None:
        return failure("NOT_FOUND", f"여행 {trip_id}을(를) 찾을 수 없습니다.")
    if find(data["attractions"], attraction_id) is None:
        return failure("NOT_FOUND", f"관광지 {attraction_id}을(를) 찾을 수 없습니다.")
    if not 1 <= day <= trip["days"]:
        return failure(
            "INVALID_INPUT",
            f"{trip_id}은(는) {trip['days']}일 여행입니다. 일차는 1~{trip['days']} 사이여야 합니다.",
        )
    duplicate = any(
        item["trip_id"] == trip_id
        and item["day"] == day
        and item["attraction_id"] == attraction_id
        for item in data["itineraries"]
    )
    if duplicate:
        return failure(
            "DUPLICATE",
            f"{trip_id} {day}일차에 {attraction_id}이(가) 이미 등록되어 있습니다.",
        )

    data["itineraries"].append(
        {"trip_id": trip_id, "day": day, "attraction_id": attraction_id}
    )
    save_data(data)
    return success(trip_id=trip_id, day=day, attraction_id=attraction_id)


DOMAIN_TOOLS = (search_attractions, calculate_trip_cost, add_itinerary_item)
