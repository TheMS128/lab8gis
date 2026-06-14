import math
import time
import json
import requests
import pygeohash as pgh


class GeoAppException(Exception):
    """Базовый класс для всех ошибок нашего приложения."""
    pass


class GeohashDecodeError(GeoAppException):
    """Выбрасывается при неверном формате геохеша."""
    pass


class GeocodingError(GeoAppException):
    """Выбрасывается при проблемах с определением адреса."""
    pass


class RoutingError(GeoAppException):
    """Выбрасывается при невозможности проложить маршрут."""
    pass


ORS_API_KEY = "123="  # Заглушка
HEADERS_OSM = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36 UfaGeoLab_Var17/1.0 (student123@gmail.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
}

UFA_LAT = 54.72614
UFA_LON = 55.94254


def demo_geohash(lat, lon, precision=7):
    gh = pgh.encode(lat, lon, precision=precision)
    print(f"[Геохеш] Координаты ({lat}, {lon}) закодированы в: {gh}")
    return gh


def demo_geocoding(lat, lon):
    url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&accept-language=ru"
    time.sleep(1.2)

    resp = requests.get(url, headers=HEADERS_OSM, timeout=10)

    if resp.status_code != 200:
        raise GeocodingError(f"HTTP {resp.status_code}: Сервер OSM отклонил запрос")

    data = resp.json()
    if "display_name" not in data:
        raise GeocodingError(f"Адрес не найден для координат {lat}, {lon}")

    addr = data["display_name"]
    print(f"[Геокодинг] Адрес точки: {addr}")
    return addr


def demo_tiling(lat, lon, zoom=14):
    lat_rad = math.radians(lat)
    n = 2.0 ** zoom
    x_tile = int((lon + 180.0) / 360.0 * n)
    y_tile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)

    url = f"https://tile.openstreetmap.org/{zoom}/{x_tile}/{y_tile}.png"
    print(f"[Тайлинг] Запрашиваем тайл Z:{zoom} X:{x_tile} Y:{y_tile} -> {url}")

    resp = requests.get(url, headers=HEADERS_OSM, timeout=10)
    if resp.status_code != 200:
        print(f"[Тайлинг] Ошибка загрузки тайла. HTTP {resp.status_code}")
        return

    filename = "ufa_tile.png"
    with open(filename, "wb") as f:
        f.write(resp.content)
    print(f"[Тайлинг] Успешно! Файл сохранен как {filename}")


def demo_isochrone(lat, lon):
    if ORS_API_KEY == "123=":
        print("[Изохроны] ПРОПУСК. Вставьте валидный ключ API OpenRouteService.")
        return

    url = "https://api.openrouteservice.org/v2/isochrones/driving-car"
    headers = {
        'Authorization': ORS_API_KEY,
        'Content-Type': 'application/json; charset=utf-8'
    }
    payload = {"locations": [[lon, lat]], "range": [900]}

    resp = requests.post(url, json=payload, headers=headers, timeout=10)
    if resp.status_code == 200:
        filename = "ufa_isochrone.geojson"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(resp.json(), f, ensure_ascii=False, indent=2)
        print(f"[Изохроны] Успешно! Полигон доступности сохранен в {filename}")
    else:
        print(f"[Изохроны] Ошибка: HTTP {resp.status_code} - {resp.text}")


def demo_routing(lon1, lat1, lon2, lat2):
    url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?geometries=geojson&overview=full"
    resp = requests.get(url, timeout=10)

    if resp.status_code != 200:
        raise RoutingError(f"HTTP {resp.status_code}: Ошибка сервера маршрутизации OSRM")

    data = resp.json()
    if data.get("code") != "Ok" or "routes" not in data or len(data["routes"]) == 0:
        raise RoutingError("OSRM ответил статусом 'OK', но маршрут между точками проложить невозможно (нет дорог)")

    print("[Маршрутизация] Маршрут OSRM успешно рассчитан!")
    return data["routes"][0]["geometry"]


def solve_individual_task(gh1, gh2, example_num):
    print(f"\n=== ПРИМЕР {example_num}: {gh1} -> {gh2} ===")

    try:
        try:
            lat1, lon1 = pgh.decode(gh1)
            lat2, lon2 = pgh.decode(gh2)
        except Exception as e:
            raise GeohashDecodeError(f"Строка содержит недопустимые символы. Оригинальная ошибка: {e}")

        addr1 = demo_geocoding(lat1, lon1)
        addr2 = demo_geocoding(lat2, lon2)

        route_geom = demo_routing(lon1, lat1, lon2, lat2)

        geojson_output = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"type": "Route", "start": addr1, "end": addr2},
                    "geometry": route_geom
                },
                {
                    "type": "Feature",
                    "properties": {"type": "Waypoint", "address": addr1},
                    "geometry": {"type": "Point", "coordinates": [lon1, lat1]}
                },
                {
                    "type": "Feature",
                    "properties": {"type": "Waypoint", "address": addr2},
                    "geometry": {"type": "Point", "coordinates": [lon2, lat2]}
                }
            ]
        }
        filename = f"ufa_task_route_example_{example_num}.geojson"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(geojson_output, f, ensure_ascii=False, indent=2)
        print(f"✅ Успешно! Маршрут сохранен в {filename}")

    except GeohashDecodeError as e:
        print(f"❌ [ОШИБКА ДАННЫХ] Невалидный геохеш: {e}")
    except GeocodingError as e:
        print(f"❌ [ОШИБКА API] Сбой геокодирования: {e}")
    except RoutingError as e:
        print(f"❌ [ОШИБКА БИЗНЕС-ЛОГИКИ] Сбой построения маршрута: {e}")
    except requests.exceptions.RequestException as e:
        print(f"❌ [СЕТЕВАЯ ОШИБКА] Проблема с соединением (Таймаут или отказ сети): {e}")
    except Exception as e:
        print(f"❌ [КРИТИЧЕСКАЯ ОШИБКА] Непредвиденный сбой системы: {e}")


if __name__ == "__main__":
    print("=== ЧАСТЬ 1: ДЕМОНСТРАЦИЯ ВСЕХ API ===")
    my_geohash = demo_geohash(UFA_LAT, UFA_LON)
    demo_geocoding(UFA_LAT, UFA_LON)
    demo_tiling(UFA_LAT, UFA_LON)
    demo_isochrone(UFA_LAT, UFA_LON)

    print("\n=== ЧАСТЬ 2 И 3: 5 ПРИМЕРОВ С ОБОРОНИТЕЛЬНЫМ ПРОЕКТИРОВАНИЕМ ===")
    gh_center = my_geohash
    gh_station = pgh.encode(54.7434, 55.9461, precision=7)
    gh_airport = "v30epu0"
    gh_forest = "v30m999"
    gh_bad = "ОШИБКА_123"

    solve_individual_task(gh_center, gh_station, 1)
    solve_individual_task(gh_center, gh_airport, 2)
    solve_individual_task(gh_center, gh_bad, 3)
    solve_individual_task(gh_center, gh_forest, 4)
    solve_individual_task(gh_center, gh_center, 5)