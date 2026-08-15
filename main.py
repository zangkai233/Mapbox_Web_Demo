import os
import json
import re
import asyncio
import traceback

import httpx

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


# =========================================================
# ENVIRONMENT VARIABLES
# =========================================================

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
MAPBOX_TOKEN = os.getenv("MAPBOX_TOKEN")

DEEPSEEK_MODEL = os.getenv(
    "DEEPSEEK_MODEL",
    "deepseek-v4-flash"
)


if not DEEPSEEK_API_KEY:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is missing from .env"
    )


if not MAPBOX_TOKEN:
    raise RuntimeError(
        "MAPBOX_TOKEN is missing from .env"
    )


print("")
print("====================================")
print("ENVIRONMENT")
print("====================================")
print(
    "DeepSeek key loaded:",
    bool(DEEPSEEK_API_KEY)
)
print(
    "Mapbox token loaded:",
    bool(MAPBOX_TOKEN)
)
print(
    "DeepSeek model:",
    DEEPSEEK_MODEL
)
print("====================================")
print("")


# =========================================================
# FASTAPI
# =========================================================

app = FastAPI(
    title="Toronto AI Travel Planner"
)


# Serve static frontend files
app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)


# =========================================================
# TORONTO POI DATABASE
#
# DeepSeek chooses IDs only.
# Coordinates come from our trusted database.
# =========================================================

TORONTO_POIS = {

    "uoft": {
        "id": "uoft",
        "name": "University of Toronto",
        "lng": -79.3957,
        "lat": 43.6629,
    },

    "rom": {
        "id": "rom",
        "name": "Royal Ontario Museum",
        "lng": -79.3948,
        "lat": 43.6677,
    },

    "cn_tower": {
        "id": "cn_tower",
        "name": "CN Tower",
        "lng": -79.3871,
        "lat": 43.6426,
    },

    "distillery": {
        "id": "distillery",
        "name": "Distillery District",
        "lng": -79.3596,
        "lat": 43.6503,
    },

    "st_lawrence": {
        "id": "st_lawrence",
        "name": "St. Lawrence Market",
        "lng": -79.3716,
        "lat": 43.6487,
    },

    "casa_loma": {
        "id": "casa_loma",
        "name": "Casa Loma",
        "lng": -79.4094,
        "lat": 43.6780,
    },

    "kensington": {
        "id": "kensington",
        "name": "Kensington Market",
        "lng": -79.4008,
        "lat": 43.6545,
    },

    "ago": {
        "id": "ago",
        "name": "Art Gallery of Ontario",
        "lng": -79.3929,
        "lat": 43.6536,
    },

    "city_hall": {
        "id": "city_hall",
        "name": "Nathan Phillips Square",
        "lng": -79.3832,
        "lat": 43.6534,
    },

    "harbourfront": {
        "id": "harbourfront",
        "name": "Harbourfront Centre",
        "lng": -79.3819,
        "lat": 43.6388,
    },
}


# =========================================================
# REQUEST MODEL
# =========================================================

class PlanRequest(BaseModel):

    prompt: str = (
        "I am visiting Toronto for the first time. "
        "I like architecture, museums, local food "
        "and iconic city views. "
        "Plan a relaxed one-day trip."
    )


# =========================================================
# HOME PAGE
# =========================================================

@app.get("/")
async def home():

    return FileResponse(
        "static/index.html"
    )


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/api/health")
async def health():

    return {
        "status": "ok",
        "deepseek": bool(DEEPSEEK_API_KEY),
        "mapbox": bool(MAPBOX_TOKEN),
        "model": DEEPSEEK_MODEL,
    }


# =========================================================
# FRONTEND CONFIG
#
# Mapbox pk token is public.
# DeepSeek secret key is NEVER sent to frontend.
# =========================================================

@app.get("/api/config")
async def config():

    return {
        "mapbox_token": MAPBOX_TOKEN
    }


# =========================================================
# JSON PARSER
# =========================================================

def parse_ai_json(content: str):

    if not content:

        raise ValueError(
            "DeepSeek returned empty content."
        )


    content = content.strip()


    # Remove possible markdown fences
    content = re.sub(
        r"^```json\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(
        r"^```\s*",
        "",
        content
    )

    content = re.sub(
        r"\s*```$",
        "",
        content
    )


    # First attempt
    try:

        return json.loads(content)

    except json.JSONDecodeError:

        pass


    # Try to extract JSON object
    start = content.find("{")
    end = content.rfind("}")


    if (
        start != -1
        and end != -1
        and end > start
    ):

        possible_json = (
            content[start:end + 1]
        )

        try:

            return json.loads(
                possible_json
            )

        except json.JSONDecodeError:

            pass


    raise ValueError(
        "DeepSeek did not return valid JSON. "
        f"Response begins with: {content[:500]}"
    )


# =========================================================
# DEEPSEEK
# =========================================================

async def ask_deepseek(
    user_prompt: str
):

    # Build simplified POI catalogue
    catalogue = [

        {
            "id": poi["id"],
            "name": poi["name"],
        }

        for poi
        in TORONTO_POIS.values()

    ]


    system_prompt = f"""
You are an expert Toronto travel planner.

Create a realistic one-day Toronto sightseeing itinerary.

The user will describe what kind of trip they want.

You MUST choose exactly 5 DIFFERENT attractions from the
provided attraction catalogue.

AVAILABLE TORONTO ATTRACTIONS:

{json.dumps(catalogue, ensure_ascii=False)}

IMPORTANT RULES:

1. Choose exactly 5 different stops.
2. Every stop ID MUST exist in the catalogue.
3. Never invent an attraction.
4. Never invent coordinates.
5. Never repeat a stop.
6. Consider the user's interests.
7. Prefer geographically sensible choices.
8. Keep explanations concise.
9. stay_minutes must be an integer between 30 and 180.
10. Return JSON only.
11. Do not include markdown.
12. Do not include text before or after the JSON.

Return JSON using this exact structure:

{{
    "title": "Short itinerary title",
    "summary": "One or two sentence description of the day",
    "stops": [
        {{
            "id": "catalogue_id",
            "why": "Short reason why this fits the user",
            "stay_minutes": 60
        }}
    ]
}}

The stops array MUST contain exactly 5 items.
"""


    payload = {

        "model":
            DEEPSEEK_MODEL,

        # We do not need reasoning for simple POI selection.
        "thinking": {
            "type": "disabled"
        },

        "messages": [

            {
                "role": "system",
                "content": system_prompt,
            },

            {
                "role": "user",
                "content": user_prompt,
            },

        ],

        # Force structured JSON response
        "response_format": {
            "type": "json_object"
        },

        "temperature":
            0.6,

        "max_tokens":
            1800,
    }


    headers = {

        "Authorization":
            f"Bearer {DEEPSEEK_API_KEY}",

        "Content-Type":
            "application/json",

    }


    # =====================================================
    # RETRY CONFIG
    # =====================================================

    max_attempts = 3

    last_error = None


    for attempt in range(
        1,
        max_attempts + 1
    ):

        print("")
        print("====================================")
        print(
            f"Calling DeepSeek "
            f"(attempt {attempt}/{max_attempts})"
        )
        print(
            "Model:",
            DEEPSEEK_MODEL
        )
        print(
            "Thinking: DISABLED"
        )
        print("====================================")


        try:

            async with httpx.AsyncClient(
                timeout=httpx.Timeout(60.0)
            ) as client:

                response = await client.post(

                    "https://api.deepseek.com/chat/completions",

                    headers=headers,

                    json=payload,

                )


            print(
                "DeepSeek HTTP status:",
                response.status_code
            )


            # =================================================
            # HTTP FAILURE
            # =================================================

            if response.status_code != 200:

                error_text = (
                    response.text[:1000]
                )

                print(
                    "DeepSeek HTTP error:"
                )

                print(
                    error_text
                )


                last_error = (
                    f"DeepSeek API returned "
                    f"HTTP {response.status_code}: "
                    f"{error_text}"
                )


                # Retry temporary errors
                if (
                    response.status_code
                    in {
                        429,
                        500,
                        502,
                        503,
                        504,
                    }
                    and attempt < max_attempts
                ):

                    wait_seconds = (
                        1.5 * attempt
                    )

                    print(
                        f"Retrying in "
                        f"{wait_seconds:.1f}s..."
                    )

                    await asyncio.sleep(
                        wait_seconds
                    )

                    continue


                raise HTTPException(
                    status_code=502,
                    detail=last_error,
                )


            # =================================================
            # PARSE API RESPONSE
            # =================================================

            try:

                data = response.json()

            except Exception as exc:

                last_error = (
                    "DeepSeek returned invalid "
                    f"HTTP JSON: {exc}"
                )

                print(
                    last_error
                )


                if attempt < max_attempts:

                    await asyncio.sleep(
                        1.5 * attempt
                    )

                    continue


                raise HTTPException(
                    status_code=502,
                    detail=last_error,
                )


            # =================================================
            # CHOICE
            # =================================================

            choices = data.get(
                "choices",
                []
            )


            if not choices:

                print(
                    "DeepSeek returned no choices."
                )

                print(
                    json.dumps(
                        data,
                        ensure_ascii=False,
                        indent=2
                    )[:3000]
                )


                last_error = (
                    "DeepSeek returned no choices."
                )


                if attempt < max_attempts:

                    await asyncio.sleep(
                        1.5 * attempt
                    )

                    continue


                raise HTTPException(
                    status_code=502,
                    detail=last_error,
                )


            choice = choices[0]

            message = choice.get(
                "message",
                {}
            )


            finish_reason = choice.get(
                "finish_reason"
            )


            content = (
                message.get(
                    "content"
                )
                or ""
            ).strip()


            reasoning_content = (
                message.get(
                    "reasoning_content"
                )
                or ""
            ).strip()


            usage = data.get(
                "usage",
                {}
            )


            # =================================================
            # DEBUG INFO
            # =================================================

            print("")
            print(
                "DeepSeek response info:"
            )

            print(
                "finish_reason:",
                finish_reason
            )

            print(
                "content length:",
                len(content)
            )

            print(
                "reasoning_content length:",
                len(reasoning_content)
            )

            print(
                "usage:",
                usage
            )


            # =================================================
            # EMPTY CONTENT
            # =================================================

            if not content:

                print("")
                print(
                    "WARNING:"
                    " DeepSeek returned empty content."
                )

                print(
                    "Full response:"
                )

                print(
                    json.dumps(
                        data,
                        ensure_ascii=False,
                        indent=2
                    )[:4000]
                )


                last_error = (
                    "DeepSeek returned HTTP 200 "
                    "but final content was empty. "
                    f"finish_reason={finish_reason}"
                )


                if attempt < max_attempts:

                    wait_seconds = (
                        1.5 * attempt
                    )

                    print(
                        f"Retrying in "
                        f"{wait_seconds:.1f}s..."
                    )

                    await asyncio.sleep(
                        wait_seconds
                    )

                    continue


                raise HTTPException(
                    status_code=502,
                    detail=last_error,
                )


            # =================================================
            # SHOW MODEL OUTPUT
            # =================================================

            print("")
            print(
                "DeepSeek raw output:"
            )

            print(
                content
            )

            print("")


            # =================================================
            # PARSE MODEL JSON
            # =================================================

            try:

                ai_result = parse_ai_json(
                    content
                )


            except Exception as exc:

                last_error = (
                    f"Could not parse "
                    f"DeepSeek JSON: {exc}"
                )

                print(
                    last_error
                )


                if attempt < max_attempts:

                    await asyncio.sleep(
                        1.5 * attempt
                    )

                    continue


                raise HTTPException(
                    status_code=502,
                    detail=last_error,
                )


            # =================================================
            # SUCCESS
            # =================================================

            return ai_result


        except HTTPException:

            raise


        except httpx.TimeoutException:

            last_error = (
                "DeepSeek request timed out."
            )

            print(
                last_error
            )


            if attempt < max_attempts:

                await asyncio.sleep(
                    1.5 * attempt
                )

                continue


        except Exception as exc:

            last_error = (
                f"{type(exc).__name__}: "
                f"{str(exc)}"
            )

            print(
                "DeepSeek request error:"
            )

            print(
                last_error
            )


            if attempt < max_attempts:

                await asyncio.sleep(
                    1.5 * attempt
                )

                continue


    raise HTTPException(
        status_code=502,
        detail=(
            last_error
            or "DeepSeek request failed."
        ),
    )


# =========================================================
# VALIDATE AI POIs
# =========================================================

def build_stops(
    ai_plan: dict
):

    if not isinstance(
        ai_plan,
        dict
    ):

        raise ValueError(
            "AI response must be a JSON object."
        )


    ai_stops = ai_plan.get(
        "stops",
        []
    )


    if not isinstance(
        ai_stops,
        list
    ):

        ai_stops = []


    stops = []

    used_ids = set()


    # =====================================================
    # READ AI STOPS
    # =====================================================

    for item in ai_stops:

        if not isinstance(
            item,
            dict
        ):

            continue


        poi_id = item.get(
            "id"
        )


        if poi_id not in TORONTO_POIS:

            print(
                "Ignoring invalid POI ID:",
                poi_id
            )

            continue


        if poi_id in used_ids:

            print(
                "Ignoring duplicate POI:",
                poi_id
            )

            continue


        poi = TORONTO_POIS[
            poi_id
        ].copy()


        poi["why"] = str(
            item.get(
                "why",
                "Recommended by the AI travel planner."
            )
        )


        try:

            stay_minutes = int(
                item.get(
                    "stay_minutes",
                    60
                )
            )

        except (
            TypeError,
            ValueError
        ):

            stay_minutes = 60


        # Clamp duration
        stay_minutes = max(
            30,
            min(
                stay_minutes,
                180
            )
        )


        poi["stay_minutes"] = (
            stay_minutes
        )


        stops.append(
            poi
        )


        used_ids.add(
            poi_id
        )


        if len(stops) == 5:

            break


    # =====================================================
    # FALLBACK
    #
    # If DeepSeek returns fewer than five valid stops,
    # fill the remaining ones from our known database.
    # =====================================================

    fallback_ids = [

        "uoft",
        "rom",
        "ago",
        "kensington",
        "cn_tower",
        "st_lawrence",
        "city_hall",
        "distillery",
        "harbourfront",
        "casa_loma",

    ]


    for poi_id in fallback_ids:

        if len(stops) >= 5:

            break


        if poi_id in used_ids:

            continue


        poi = TORONTO_POIS[
            poi_id
        ].copy()


        poi["why"] = (
            "A classic Toronto attraction."
        )


        poi["stay_minutes"] = 60


        stops.append(
            poi
        )


        used_ids.add(
            poi_id
        )


    if len(stops) != 5:

        raise ValueError(
            "Unable to create exactly five attractions."
        )


    return stops


# =========================================================
# MAPBOX OPTIMIZATION
# =========================================================

async def optimize_route(
    stops
):

    # =====================================================
    # Build:
    #
    # lng,lat;lng,lat;lng,lat...
    # =====================================================

    coordinate_string = ";".join(

        f'{stop["lng"]},{stop["lat"]}'

        for stop in stops

    )


    url = (

        "https://api.mapbox.com/"
        "optimized-trips/v1/"
        "mapbox/walking/"
        f"{coordinate_string}"

    )


    params = {

        "access_token":
            MAPBOX_TOKEN,

        "source":
            "first",

        "destination":
            "last",

        "roundtrip":
            "false",

        "geometries":
            "geojson",

        "overview":
            "full",

        "steps":
            "false",

    }


    print("")
    print("====================================")
    print(
        "Calling Mapbox Optimization..."
    )
    print(
        "Coordinates:",
        coordinate_string
    )
    print("====================================")


    try:

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(30.0)
        ) as client:

            response = await client.get(
                url,
                params=params
            )


    except httpx.TimeoutException:

        raise HTTPException(
            status_code=502,
            detail=(
                "Mapbox Optimization request timed out."
            ),
        )


    print(
        "Mapbox HTTP status:",
        response.status_code
    )


    # =====================================================
    # HTTP FAILURE
    # =====================================================

    if response.status_code != 200:

        print(
            "Mapbox error:"
        )

        print(
            response.text
        )


        raise HTTPException(
            status_code=502,
            detail=(
                f"Mapbox API error "
                f"({response.status_code}): "
                f"{response.text[:1000]}"
            ),
        )


    # =====================================================
    # PARSE RESPONSE
    # =====================================================

    try:

        data = response.json()

    except Exception as exc:

        raise HTTPException(
            status_code=502,
            detail=(
                "Mapbox returned invalid JSON: "
                f"{exc}"
            ),
        )


    # =====================================================
    # MAPBOX STATUS
    # =====================================================

    if data.get("code") != "Ok":

        raise HTTPException(
            status_code=502,
            detail=(
                "Mapbox routing failed: "
                + json.dumps(
                    data,
                    ensure_ascii=False
                )[:1500]
            ),
        )


    trips = data.get(
        "trips",
        []
    )


    waypoints = data.get(
        "waypoints",
        []
    )


    if not trips:

        raise HTTPException(
            status_code=502,
            detail=(
                "Mapbox returned no optimized trip."
            ),
        )


    if len(waypoints) != len(stops):

        raise HTTPException(
            status_code=502,
            detail=(
                "Mapbox waypoint count "
                "does not match stop count."
            ),
        )


    trip = trips[0]


    # =====================================================
    # OPTIMIZED STOP ORDER
    #
    # Mapbox's waypoint_index tells us the optimized
    # position of each original input coordinate.
    # =====================================================

    ordered_stops = [
        None
    ] * len(stops)


    for (
        original_index,
        waypoint
    ) in enumerate(waypoints):

        optimized_index = (
            waypoint.get(
                "waypoint_index"
            )
        )


        if optimized_index is None:

            raise HTTPException(
                status_code=502,
                detail=(
                    "Mapbox waypoint_index missing."
                ),
            )


        stop = stops[
            original_index
        ].copy()


        # Mapbox snapped location
        location = waypoint.get(
            "location"
        )


        if (
            isinstance(location, list)
            and len(location) >= 2
        ):

            stop["route_lng"] = (
                location[0]
            )

            stop["route_lat"] = (
                location[1]
            )


        ordered_stops[
            optimized_index
        ] = stop


    # =====================================================
    # VALIDATE ORDER
    # =====================================================

    if any(
        stop is None
        for stop in ordered_stops
    ):

        raise HTTPException(
            status_code=502,
            detail=(
                "Could not determine "
                "Mapbox optimized stop order."
            ),
        )


    print("")
    print(
        "Optimized order:"
    )


    for (
        index,
        stop
    ) in enumerate(
        ordered_stops,
        start=1
    ):

        print(
            f"{index}. "
            f"{stop['name']}"
        )


    # =====================================================
    # GEOMETRY
    # =====================================================

    geometry = trip.get(
        "geometry"
    )


    if not geometry:

        raise HTTPException(
            status_code=502,
            detail=(
                "Mapbox route geometry missing."
            ),
        )


    distance_meters = trip.get(
        "distance",
        0
    )


    duration_seconds = trip.get(
        "duration",
        0
    )


    return {

        "stops":
            ordered_stops,

        "geometry":
            geometry,

        "distance_km":
            round(
                distance_meters / 1000,
                2
            ),

        "duration_minutes":
            round(
                duration_seconds / 60
            ),

    }


# =========================================================
# MAIN TRIP ENDPOINT
# =========================================================

@app.post("/api/plan")
async def create_plan(
    request: PlanRequest
):

    try:

        print("")
        print("")
        print(
            "####################################"
        )
        print(
            "NEW TRIP REQUEST"
        )
        print(
            "####################################"
        )

        print(
            "Prompt:",
            request.prompt
        )


        # =================================================
        # STEP 1
        # DeepSeek chooses attractions
        # =================================================

        print("")
        print(
            "STEP 1: Asking DeepSeek..."
        )


        ai_plan = await ask_deepseek(
            request.prompt
        )


        print(
            "STEP 1 COMPLETE ✅"
        )


        # =================================================
        # STEP 2
        # Validate and attach coordinates
        # =================================================

        print("")
        print(
            "STEP 2: Building POIs..."
        )


        stops = build_stops(
            ai_plan
        )


        print("")
        print(
            "Selected POIs:"
        )


        for stop in stops:

            print(
                "-",
                stop["name"]
            )


        print(
            "STEP 2 COMPLETE ✅"
        )


        # =================================================
        # STEP 3
        # Mapbox route optimization
        # =================================================

        print("")
        print(
            "STEP 3: Optimizing route..."
        )


        route = await optimize_route(
            stops
        )


        print(
            "STEP 3 COMPLETE ✅"
        )


        # =================================================
        # BUILD FINAL RESPONSE
        # =================================================

        result = {

            "title":
                ai_plan.get(
                    "title",
                    "Toronto AI Day Trip"
                ),

            "summary":
                ai_plan.get(
                    "summary",
                    "Your AI-generated Toronto itinerary."
                ),

            "stops":
                route["stops"],

            "route": {

                "geometry":
                    route["geometry"],

                "distance_km":
                    route[
                        "distance_km"
                    ],

                "duration_minutes":
                    route[
                        "duration_minutes"
                    ],

            },

        }


        print("")
        print(
            "####################################"
        )
        print(
            "TRIP COMPLETE ✅"
        )
        print(
            "####################################"
        )
        print("")


        return result


    # Preserve intentionally generated HTTP errors
    except HTTPException:

        raise


    # Unexpected backend bug
    except Exception as exc:

        print("")
        print(
            "!!!!!!!! SERVER ERROR !!!!!!!!"
        )

        traceback.print_exc()


        raise HTTPException(
            status_code=500,
            detail=(
                f"{type(exc).__name__}: "
                f"{str(exc)}"
            ),
        )