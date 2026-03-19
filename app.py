from __future__ import annotations

import json
import re
from pathlib import Path

import folium
import geopandas as gpd
import pandas as pd
import requests
import streamlit as st
from shapely.geometry import Point
from streamlit_folium import st_folium


ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
CLEAN_DIR = DATA_DIR / "clean"
CACHE_DIR = DATA_DIR / "cache"
BERLIN_CENTER = [52.52, 13.405]
PROJECTED_CRS = "EPSG:25833"
WALKING_METERS_PER_MIN = 80.0


@st.cache_data(show_spinner=False)
def load_hospitals() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    hospitals_wgs84 = gpd.read_file(CLEAN_DIR / "hospitals_clean.gpkg").to_crs("EPSG:4326")
    hospitals_projected = hospitals_wgs84.to_crs(PROJECTED_CRS)
    hospitals_wgs84["postcode"] = hospitals_wgs84["postcode"].fillna("").astype(str).str.extract(r"(\d{5})", expand=False).fillna("")
    hospitals_projected["postcode"] = hospitals_wgs84["postcode"]
    return hospitals_wgs84, hospitals_projected


@st.cache_data(show_spinner=False)
def load_stops() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    stops_wgs84 = gpd.read_file(CLEAN_DIR / "bvg_stops_berlin.gpkg").to_crs("EPSG:4326")
    stops_projected = stops_wgs84.to_crs(PROJECTED_CRS)
    stops_wgs84["normalized_stop_id"] = stops_wgs84["stop_id"].map(normalize_stop_id)
    stops_projected["normalized_stop_id"] = stops_wgs84["normalized_stop_id"]
    return stops_wgs84, stops_projected


@st.cache_data(show_spinner=False)
def load_journey_cache() -> dict[tuple[str, str], dict[str, float | bool]]:
    journey_cache: dict[tuple[str, str], dict[str, float | bool]] = {}
    for path in CACHE_DIR.glob("journey_*.json"):
        parts = path.stem.replace("journey_", "").split("_")
        if len(parts) != 2:
            continue
        try:
            journey_cache[(parts[0], parts[1])] = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
    return journey_cache


def normalize_postcode(value: str) -> str:
    match = re.search(r"\b(\d{5})\b", value or "")
    return match.group(1) if match else ""


def normalize_stop_id(stop_id: str) -> str:
    numbers = re.findall(r"\d+", str(stop_id))
    return numbers[-1] if numbers else str(stop_id)


def geocode_postcode(postcode: str, hospitals_wgs84: gpd.GeoDataFrame) -> tuple[Point | None, str | None]:
    params = {
        "postalcode": postcode,
        "city": "Berlin",
        "country": "Germany",
        "format": "jsonv2",
        "limit": 1,
    }
    headers = {"User-Agent": "healthcare-accessibility-streamlit/1.0"}

    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params=params,
            headers=headers,
            timeout=12,
        )
        response.raise_for_status()
        matches = response.json()
        if matches:
            return Point(float(matches[0]["lon"]), float(matches[0]["lat"])), "Geocoded from postcode"
    except requests.RequestException:
        pass

    postcode_matches = hospitals_wgs84[hospitals_wgs84["postcode"] == postcode]
    if not postcode_matches.empty:
        centroid = postcode_matches.geometry.unary_union.centroid
        return centroid, "Approximated from hospital locations in the same postcode"

    return None, None


def infer_transit_modes(origin_stop_name: str, destination_stop_name: str) -> list[str]:
    modes: list[str] = []
    joined = f"{origin_stop_name} | {destination_stop_name}"

    if "S+U" in joined:
        modes.extend(["S-Bahn", "U-Bahn"])
    else:
        if re.search(r"(^|\s)S\b", joined):
            modes.append("S-Bahn")
        if re.search(r"(^|\s)U\b", joined):
            modes.append("U-Bahn")

    if "tram" in joined.lower() or "m1" in joined.lower() or "m2" in joined.lower() or "m4" in joined.lower():
        modes.append("Tram")

    if not modes:
        modes.append("Bus/Tram")
    else:
        modes.append("Bus")

    deduped: list[str] = []
    for mode in modes:
        if mode not in deduped:
            deduped.append(mode)
    return deduped


def build_route_result(
    postcode: str,
    hospitals_wgs84: gpd.GeoDataFrame,
    hospitals_projected: gpd.GeoDataFrame,
    stops_wgs84: gpd.GeoDataFrame,
    stops_projected: gpd.GeoDataFrame,
    journey_cache: dict[tuple[str, str], dict[str, float | bool]],
) -> dict[str, object] | None:
    origin_point, origin_source = geocode_postcode(postcode, hospitals_wgs84)
    if origin_point is None:
        return None

    origin_wgs84 = gpd.GeoDataFrame(
        [{"postcode": postcode, "source": origin_source}],
        geometry=[origin_point],
        crs="EPSG:4326",
    )
    origin_projected = origin_wgs84.to_crs(PROJECTED_CRS)
    origin_geometry_projected = origin_projected.geometry.iloc[0]

    hospitals_projected = hospitals_projected.copy()
    hospitals_projected["distance_to_origin_m"] = hospitals_projected.distance(origin_geometry_projected)
    nearest_hospital = hospitals_projected.sort_values("distance_to_origin_m").iloc[0]
    nearest_hospital_wgs84 = hospitals_wgs84.loc[nearest_hospital.name]

    hospital_geometry_projected = nearest_hospital.geometry
    origin_stop_candidates = stops_projected.assign(distance_to_origin_m=stops_projected.distance(origin_geometry_projected)).sort_values("distance_to_origin_m").head(8)
    destination_stop_candidates = stops_projected.assign(distance_to_hospital_m=stops_projected.distance(hospital_geometry_projected)).sort_values("distance_to_hospital_m").head(8)

    best_option: dict[str, object] | None = None
    for _, origin_stop in origin_stop_candidates.iterrows():
        for _, destination_stop in destination_stop_candidates.iterrows():
            route_key = None
            journey_data = None
            for candidate_key in [
                (origin_stop["normalized_stop_id"], destination_stop["normalized_stop_id"]),
                (destination_stop["normalized_stop_id"], origin_stop["normalized_stop_id"]),
            ]:
                if candidate_key in journey_cache:
                    route_key = candidate_key
                    journey_data = journey_cache[candidate_key]
                    break

            if journey_data is None:
                continue

            walk_start_minutes = float(origin_stop["distance_to_origin_m"]) / WALKING_METERS_PER_MIN
            walk_end_minutes = float(destination_stop["distance_to_hospital_m"]) / WALKING_METERS_PER_MIN
            transit_minutes = float(journey_data.get("minutes", 0.0))
            total_minutes = transit_minutes + walk_start_minutes + walk_end_minutes

            candidate = {
                "origin_stop": origin_stop,
                "destination_stop": destination_stop,
                "route_key": route_key,
                "transit_minutes": transit_minutes,
                "walk_start_minutes": walk_start_minutes,
                "walk_end_minutes": walk_end_minutes,
                "total_minutes": total_minutes,
                "estimated": bool(journey_data.get("estimated", False)),
            }

            if best_option is None or total_minutes < float(best_option["total_minutes"]):
                best_option = candidate

    if best_option is None:
        direct_distance_km = float(nearest_hospital["distance_to_origin_m"]) / 1000.0
        total_minutes = (direct_distance_km / 25.0) * 60.0 + 8.0
        return {
            "origin": origin_wgs84.iloc[0],
            "hospital": nearest_hospital_wgs84,
            "hospital_distance_km": direct_distance_km,
            "origin_source": origin_source,
            "mode_hints": ["Bus", "Train/Tram"],
            "route_available": False,
            "transit_minutes": total_minutes,
            "walk_start_minutes": 0.0,
            "walk_end_minutes": 0.0,
            "total_minutes": total_minutes,
            "estimated": True,
        }

    origin_stop_wgs84 = stops_wgs84.loc[best_option["origin_stop"].name]
    destination_stop_wgs84 = stops_wgs84.loc[best_option["destination_stop"].name]

    return {
        "origin": origin_wgs84.iloc[0],
        "hospital": nearest_hospital_wgs84,
        "hospital_distance_km": float(nearest_hospital["distance_to_origin_m"]) / 1000.0,
        "origin_source": origin_source,
        "mode_hints": infer_transit_modes(origin_stop_wgs84["stop_name"], destination_stop_wgs84["stop_name"]),
        "route_available": True,
        "origin_stop": origin_stop_wgs84,
        "destination_stop": destination_stop_wgs84,
        "transit_minutes": best_option["transit_minutes"],
        "walk_start_minutes": best_option["walk_start_minutes"],
        "walk_end_minutes": best_option["walk_end_minutes"],
        "total_minutes": best_option["total_minutes"],
        "estimated": bool(best_option["estimated"]),
    }


def build_map(route_result: dict[str, object]) -> folium.Map:
    origin = route_result["origin"]
    hospital = route_result["hospital"]

    center_lat = (origin.geometry.y + hospital.geometry.y) / 2
    center_lon = (origin.geometry.x + hospital.geometry.x) / 2

    route_map = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles="CartoDB positron")

    folium.Marker(
        location=[origin.geometry.y, origin.geometry.x],
        tooltip=f"Postcode {origin['postcode']}",
        popup=f"Postcode {origin['postcode']}<br>{route_result['origin_source']}",
        icon=folium.Icon(color="blue", icon="home"),
    ).add_to(route_map)

    folium.Marker(
        location=[hospital.geometry.y, hospital.geometry.x],
        tooltip=hospital.get("name", "Nearest hospital"),
        popup=(
            f"<b>{hospital.get('name', 'Nearest hospital')}</b><br>"
            f"Postcode: {hospital.get('postcode') or 'N/A'}<br>"
            f"District: {hospital.get('bezirk') or 'N/A'}"
        ),
        icon=folium.Icon(color="red", icon="plus-sign"),
    ).add_to(route_map)

    if route_result["route_available"]:
        origin_stop = route_result["origin_stop"]
        destination_stop = route_result["destination_stop"]

        folium.CircleMarker(
            location=[origin_stop.geometry.y, origin_stop.geometry.x],
            radius=6,
            color="#1d4ed8",
            fill=True,
            fill_opacity=0.9,
            popup=f"Origin stop: {origin_stop['stop_name']}",
        ).add_to(route_map)

        folium.CircleMarker(
            location=[destination_stop.geometry.y, destination_stop.geometry.x],
            radius=6,
            color="#0f766e",
            fill=True,
            fill_opacity=0.9,
            popup=f"Hospital stop: {destination_stop['stop_name']}",
        ).add_to(route_map)

        folium.PolyLine(
            locations=[
                [origin.geometry.y, origin.geometry.x],
                [origin_stop.geometry.y, origin_stop.geometry.x],
            ],
            color="#60a5fa",
            weight=4,
            opacity=0.85,
            tooltip="Walk to origin stop",
        ).add_to(route_map)

        folium.PolyLine(
            locations=[
                [origin_stop.geometry.y, origin_stop.geometry.x],
                [destination_stop.geometry.y, destination_stop.geometry.x],
            ],
            color="#7c3aed",
            weight=5,
            opacity=0.85,
            tooltip="Cached transit segment",
        ).add_to(route_map)

        folium.PolyLine(
            locations=[
                [destination_stop.geometry.y, destination_stop.geometry.x],
                [hospital.geometry.y, hospital.geometry.x],
            ],
            color="#34d399",
            weight=4,
            opacity=0.85,
            tooltip="Walk to hospital",
        ).add_to(route_map)
    else:
        folium.PolyLine(
            locations=[
                [origin.geometry.y, origin.geometry.x],
                [hospital.geometry.y, hospital.geometry.x],
            ],
            color="#7c3aed",
            weight=5,
            opacity=0.85,
            tooltip="Approximate route",
        ).add_to(route_map)

    return route_map


def main() -> None:
    st.set_page_config(page_title="Hospital Route Finder", layout="wide")
    st.title("Berlin Hospital Route Finder")
    st.write("Enter a Berlin postcode to find the nearest hospital, view an approximate route, and see a public-transit time estimate.")

    hospitals_wgs84, hospitals_projected = load_hospitals()
    stops_wgs84, stops_projected = load_stops()
    journey_cache = load_journey_cache()

    postcode_input = st.text_input("Berlin postcode", placeholder="Example: 10117", max_chars=5)
    postcode = normalize_postcode(postcode_input)

    if postcode_input and not postcode:
        st.warning("Enter a valid 5-digit Berlin postcode.")
        return

    if not postcode:
        preview_map = folium.Map(location=BERLIN_CENTER, zoom_start=11, tiles="CartoDB positron")
        st_folium(preview_map, use_container_width=True, height=520)
        return

    with st.spinner("Calculating route..."):
        route_result = build_route_result(
            postcode,
            hospitals_wgs84,
            hospitals_projected,
            stops_wgs84,
            stops_projected,
            journey_cache,
        )

    if route_result is None:
        st.error("That postcode could not be located from local data or the geocoding service.")
        return

    hospital = route_result["hospital"]
    mode_text = ", ".join(route_result["mode_hints"])

    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Nearest hospital", hospital.get("name", "Unknown"))
    metric_col2.metric("Estimated time", f"{route_result['total_minutes']:.1f} min")
    metric_col3.metric("Suggested modes", mode_text)

    st.write(
        f"Hospital postcode: {hospital.get('postcode') or 'N/A'} | District: {hospital.get('bezirk') or 'N/A'} | "
        f"Distance to hospital: {route_result['hospital_distance_km']:.2f} km"
    )

    if route_result["route_available"]:
        st.caption(
            "Transit time uses the nearest cached BVG stop pair plus approximate walking time to and from those stops."
        )
        st.write(
            f"Transit segment: {route_result['transit_minutes']:.1f} min | "
            f"Walk to stop: {route_result['walk_start_minutes']:.1f} min | "
            f"Walk to hospital: {route_result['walk_end_minutes']:.1f} min"
        )
    else:
        st.caption(
            "No cached stop-to-stop journey was available for this postcode-hospital pair, so the app shows an approximate public-transit estimate."
        )

    route_map = build_map(route_result)
    st_folium(route_map, use_container_width=True, height=560)


if __name__ == "__main__":
    main()