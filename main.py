import math
import time
import json
import requests
import pygeohash as pgh

ORS_API_KEY = "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6IjQ0YmZkYmY5YjM2YzRkMDBiMmZiZjViNTA4MmNmNDhmIiwiaCI6Im11cm11cjY0In0="

HEADERS_OSM = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36 UfaGeoLab_Var17/1.0 (student123@gmail.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
}

UFA_LAT = 54.72614
UFA_LON = 55.94254


def demo_geohash(lat, lon, precision=7):
    """1. Определение геохеша территории"""
    gh = pgh.encode(lat, lon, precision=precision)
    print(f"[Геохеш] Координаты ({lat}, {lon}) закодированы в: {gh}")
    return gh


def demo_geocoding(lat, lon):
    """2. Геокодинг (Обратный) через OSM Nominatim"""
    url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&accept-language=ru"
    time.sleep(1.2)
    resp = requests.get(url, headers=HEADERS_OSM)
    if resp.status_code == 200:
        addr = resp.json().get("display_name", "Адрес не найден")
        print(f"[Геокодинг] Адрес точки: {addr}")
        return addr
    return "Ошибка геокодера"


def demo_tiling(lat, lon, zoom=14):
    """3. Тайлинг. Вычисление номера тайла и скачивание картинки OSM"""
    lat_rad = math.radians(lat)
    n = 2.0 ** zoom
    x_tile = int((lon + 180.0) / 360.0 * n)
    y_tile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)

    url = f"https://tile.openstreetmap.org/{zoom}/{x_tile}/{y_tile}.png"
    print(f"[Тайлинг] Запрашиваем тайл Z:{zoom} X:{x_tile} Y:{y_tile} -> {url}")

    resp = requests.get(url, headers=HEADERS_OSM)
    if resp.status_code == 200:
        filename = "ufa_tile.png"
        with open(filename, "wb") as f:
            f.write(resp.content)
        print(f"[Тайлинг] Успешно! Файл сохранен как {filename}")
    else:
        print("[Тайлинг] Ошибка загрузки тайла")


def demo_isochrone(lat, lon):
    """4. Построение изохрон через OpenRouteService (15 минут на авто)"""
    if ORS_API_KEY == "ТВОЙ_БЕСПЛАТНЫЙ_КЛЮЧ_OPENROUTESERVICE":
        print("[Изохроны] ПРОПУСК. Вставьте ключ API OpenRouteService в начало кода.")
        return

    url = "https://api.openrouteservice.org/v2/isochrones/driving-car"
    headers = {
        'Authorization': ORS_API_KEY,
        'Content-Type': 'application/json; charset=utf-8'
    }
    payload = {"locations": [[lon, lat]], "range": [900]}

    resp = requests.post(url, json=payload, headers=headers)
    if resp.status_code == 200:
        filename = "ufa_isochrone.geojson"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(resp.json(), f, ensure_ascii=False, indent=2)
        print(f"[Изохроны] Успешно! Полигон доступности сохранен в {filename}")
    else:
        print(f"[Изохроны] Ошибка: {resp.status_code} - {resp.text}")


def demo_routing(lon1, lat1, lon2, lat2):
    """5. Построение маршрутов через OSRM"""
    url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?geometries=geojson&overview=full"
    resp = requests.get(url)
    if resp.status_code == 200:
        data = resp.json()
        if "routes" in data and len(data["routes"]) > 0:
            print("[Маршрутизация] Маршрут OSRM успешно рассчитан!")
            return data["routes"][0]["geometry"]
    print("[Маршрутизация] Ошибка OSRM")
    return None

def solve_individual_task(gh1, gh2):
    print("\n=== ВЫПОЛНЕНИЕ ИНДИВИДУАЛЬНОЙ ЗАДАЧИ ===")

    lat1, lon1 = pgh.decode(gh1)
    lat2, lon2 = pgh.decode(gh2)
    print(f"Раскодирован {gh1} -> Широта: {lat1}, Долгота: {lon1}")
    print(f"Раскодирован {gh2} -> Широта: {lat2}, Долгота: {lon2}")

    addr1 = demo_geocoding(lat1, lon1)
    addr2 = demo_geocoding(lat2, lon2)

    route_geom = demo_routing(lon1, lat1, lon2, lat2)

    if route_geom:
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
        with open("ufa_task_route.geojson", "w", encoding="utf-8") as f:
            json.dump(geojson_output, f, ensure_ascii=False, indent=2)
        print("Индивидуальное задание выполнено! Результат в ufa_task_route.geojson")


if __name__ == "__main__":
    my_geohash = demo_geohash(UFA_LAT, UFA_LON)
    demo_geocoding(UFA_LAT, UFA_LON)
    demo_tiling(UFA_LAT, UFA_LON)
    demo_isochrone(UFA_LAT, UFA_LON)

    gh_start = my_geohash
    gh_finish = pgh.encode(54.7434, 55.9461, precision=7)

    solve_individual_task(gh_start, gh_finish)