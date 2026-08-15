let map = null;

let mapReady = false;

let markers = [];

let planning = false;


// ======================================================
// DOM
// ======================================================

const button =
    document.getElementById(
        "planButton"
    );

const promptInput =
    document.getElementById(
        "promptInput"
    );

const statusElement =
    document.getElementById(
        "status"
    );

const summaryElement =
    document.getElementById(
        "summary"
    );

const stopsElement =
    document.getElementById(
        "stops"
    );

const routeStatsElement =
    document.getElementById(
        "routeStats"
    );


// ======================================================
// UTIL
// ======================================================

function sleep(ms) {

    return new Promise(
        resolve =>
            setTimeout(
                resolve,
                ms
            )
    );
}


function setStatus(text) {

    statusElement.textContent =
        text;

    console.log(
        "[STATUS]",
        text
    );
}


// ======================================================
// INITIALIZE MAP
// ======================================================

async function initializeMap() {

    try {

        setStatus(
            "Loading Mapbox…"
        );


        // ----------------------------------------------
        // Get PUBLIC Mapbox pk token from FastAPI
        // ----------------------------------------------

        const response =
            await fetch(
                "/api/config"
            );


        if (!response.ok) {

            throw new Error(
                "Could not load Mapbox configuration."
            );

        }


        const config =
            await response.json();


        if (!config.mapbox_token) {

            throw new Error(
                "Mapbox token is missing."
            );

        }


        mapboxgl.accessToken =
            config.mapbox_token;


        // ----------------------------------------------
        // Create map
        // ----------------------------------------------

        map = new mapboxgl.Map({

            container:
                "map",

            style:
                "mapbox://styles/mapbox/standard",

            center: [
                -79.3832,
                43.6532
            ],

            zoom:
                11.8,

            pitch:
                35,

            bearing:
                0

        });


        map.addControl(

            new mapboxgl
                .NavigationControl(),

            "top-left"

        );


        // ----------------------------------------------
        // Wait for load
        // ----------------------------------------------

        await new Promise(
            (resolve, reject) => {

                map.once(
                    "load",
                    resolve
                );


                map.once(
                    "error",
                    event => {

                        console.error(
                            "Mapbox map error:",
                            event
                        );

                    }
                );

            }
        );


        mapReady = true;


        console.log(
            "MAP READY"
        );


        setStatus(
            "Map ready — tell AI what kind of trip you want."
        );


        button.disabled =
            false;

    }

    catch (error) {

        console.error(
            "MAP INITIALIZATION ERROR:",
            error
        );


        setStatus(
            `Map error: ${error.message}`
        );


        button.disabled =
            true;

    }
}


// ======================================================
// CLEAR OLD TRIP
// ======================================================

function clearTrip() {

    console.log(
        "Clearing previous trip..."
    );


    // ----------------------------------------------
    // Markers
    // ----------------------------------------------

    markers.forEach(
        marker =>
            marker.remove()
    );


    markers = [];


    // ----------------------------------------------
    // Route layer
    // ----------------------------------------------

    if (map) {

        if (
            map.getLayer(
                "route"
            )
        ) {

            map.removeLayer(
                "route"
            );

        }


        if (
            map.getSource(
                "route"
            )
        ) {

            map.removeSource(
                "route"
            );

        }

    }


    // ----------------------------------------------
    // Sidebar
    // ----------------------------------------------

    stopsElement.innerHTML =
        "";

    summaryElement.innerHTML =
        "";

    routeStatsElement.innerHTML =
        "";

}


// ======================================================
// ADD ONE STOP
// ======================================================

function addStop(
    stop,
    index
) {

    console.log(
        "Adding stop:",
        stop.name
    );


    // Use original POI position for map marker.
    const lng =
        stop.lng;

    const lat =
        stop.lat;


    // ==================================================
    // MARKER ELEMENT
    // ==================================================

    const markerElement =
        document.createElement(
            "div"
        );


    markerElement.className =
        "trip-marker";


    markerElement.textContent =
        String(
            index + 1
        );


    // ==================================================
    // POPUP
    // ==================================================

    const popupContainer =
        document.createElement(
            "div"
        );


    const popupTitle =
        document.createElement(
            "strong"
        );


    popupTitle.textContent =
        stop.name;


    const popupDescription =
        document.createElement(
            "div"
        );


    popupDescription.style.marginTop =
        "5px";


    popupDescription.textContent =
        stop.why;


    popupContainer.appendChild(
        popupTitle
    );


    popupContainer.appendChild(
        popupDescription
    );


    const popup =
        new mapboxgl.Popup({

            offset: 24,

        })
        .setDOMContent(
            popupContainer
        );


    // ==================================================
    // MARKER
    // ==================================================

    const marker =
        new mapboxgl.Marker({

            element:
                markerElement

        })

        .setLngLat([
            lng,
            lat
        ])

        .setPopup(
            popup
        )

        .addTo(
            map
        );


    markers.push(
        marker
    );


    // ==================================================
    // SIDEBAR CARD
    // ==================================================

    const card =
        document.createElement(
            "div"
        );


    card.className =
        "stop-card";


    const header =
        document.createElement(
            "div"
        );


    const number =
        document.createElement(
            "span"
        );


    number.className =
        "stop-number";


    number.textContent =
        String(
            index + 1
        );


    const title =
        document.createElement(
            "h3"
        );


    title.textContent =
        stop.name;


    title.style.marginLeft =
        "8px";


    header.appendChild(
        number
    );


    header.appendChild(
        title
    );


    const description =
        document.createElement(
            "p"
        );


    description.textContent =
        stop.why;


    const stay =
        document.createElement(
            "div"
        );


    stay.className =
        "stop-time";


    stay.textContent =
        `Suggested stay: ${stop.stay_minutes} min`;


    card.appendChild(
        header
    );


    card.appendChild(
        description
    );


    card.appendChild(
        stay
    );


    stopsElement.appendChild(
        card
    );

}


// ======================================================
// DRAW ROUTE
// ======================================================

function drawRoute(
    geometry
) {

    console.log(
        "Drawing route:",
        geometry
    );


    if (!geometry) {

        throw new Error(
            "Route geometry is missing."
        );

    }


    if (
        map.getLayer(
            "route"
        )
    ) {

        map.removeLayer(
            "route"
        );

    }


    if (
        map.getSource(
            "route"
        )
    ) {

        map.removeSource(
            "route"
        );

    }


    map.addSource(

        "route",

        {

            type:
                "geojson",

            data: {

                type:
                    "Feature",

                properties:
                    {},

                geometry:
                    geometry

            }

        }

    );


    map.addLayer({

        id:
            "route",

        type:
            "line",

        source:
            "route",

        layout: {

            "line-join":
                "round",

            "line-cap":
                "round"

        },

        paint: {

            "line-color":
                "#111111",

            "line-width":
                5,

            "line-opacity":
                0.85

        }

    });

}


// ======================================================
// FIT ALL STOPS
// ======================================================

function fitStops(
    stops
) {

    if (
        !Array.isArray(stops) ||
        stops.length === 0
    ) {

        return;

    }


    const bounds =
        new mapboxgl
            .LngLatBounds();


    stops.forEach(
        stop => {

            bounds.extend([
                stop.lng,
                stop.lat
            ]);

        }
    );


    map.fitBounds(

        bounds,

        {

            padding: {

                top:
                    90,

                bottom:
                    90,

                left:
                    90,

                right:
                    90

            },

            duration:
                1400,

            maxZoom:
                14

        }

    );

}


// ======================================================
// FETCH WITH TIMEOUT
// ======================================================

async function fetchWithTimeout(
    url,
    options = {},
    timeoutMs = 70000
) {

    const controller =
        new AbortController();


    const timeout =
        setTimeout(
            () =>
                controller.abort(),
            timeoutMs
        );


    try {

        const response =
            await fetch(

                url,

                {
                    ...options,

                    signal:
                        controller.signal
                }

            );


        return response;

    }

    finally {

        clearTimeout(
            timeout
        );

    }

}


// ======================================================
// MAIN AI PLANNER
// ======================================================

async function planTrip() {

    console.log(
        "================================"
    );

    console.log(
        "GENERATE BUTTON CLICKED"
    );

    console.log(
        "================================"
    );


    // Prevent double click
    if (planning) {

        console.log(
            "Already planning."
        );

        return;

    }


    if (!mapReady) {

        setStatus(
            "Please wait — the map is still loading."
        );

        return;

    }


    const prompt =
        promptInput.value.trim();


    if (!prompt) {

        setStatus(
            "Please describe what kind of Toronto trip you want."
        );

        return;

    }


    planning = true;

    button.disabled =
        true;


    try {

        clearTrip();


        button.textContent =
            "Planning…";


        setStatus(
            "AI is thinking about your Toronto day…"
        );


        // ==================================================
        // CALL FASTAPI
        // ==================================================

        const response =
            await fetchWithTimeout(

                "/api/plan",

                {

                    method:
                        "POST",

                    headers: {

                        "Content-Type":
                            "application/json"

                    },

                    body:
                        JSON.stringify({

                            prompt:
                                prompt

                        })

                },

                70000

            );


        console.log(
            "API HTTP STATUS:",
            response.status
        );


        // ==================================================
        // Read raw response first
        // ==================================================

        const rawText =
            await response.text();


        console.log(
            "RAW API RESPONSE:",
            rawText
        );


        let data;


        try {

            data =
                JSON.parse(
                    rawText
                );

        }

        catch {

            throw new Error(
                "Server returned invalid JSON: "
                + rawText.slice(
                    0,
                    250
                )
            );

        }


        // ==================================================
        // HTTP error
        // ==================================================

        if (!response.ok) {

            throw new Error(

                data.detail ||
                `Server error ${response.status}`

            );

        }


        // ==================================================
        // Validate response
        // ==================================================

        if (
            !Array.isArray(
                data.stops
            )
        ) {

            throw new Error(
                "Server response does not contain stops."
            );

        }


        if (
            data.stops.length !== 5
        ) {

            throw new Error(
                `Expected 5 stops but received ${data.stops.length}.`
            );

        }


        if (
            !data.route ||
            !data.route.geometry
        ) {

            throw new Error(
                "Server response does not contain a route."
            );

        }


        const plan =
            data;


        console.log(
            "FINAL PLAN:",
            plan
        );


        // ==================================================
        // AI RESULT
        // ==================================================

        setStatus(
            "AI itinerary ready — preparing your map…"
        );


        // ==================================================
        // TITLE
        // ==================================================

        const title =
            document.createElement(
                "h2"
            );


        title.textContent =
            plan.title;


        const summary =
            document.createElement(
                "p"
            );


        summary.textContent =
            plan.summary;


        summaryElement.appendChild(
            title
        );


        summaryElement.appendChild(
            summary
        );


        // ==================================================
        // Move camera first
        // ==================================================

        fitStops(
            plan.stops
        );


        await sleep(
            1000
        );


        // ==================================================
        // Reveal POIs one at a time
        // ==================================================

        for (
            let i = 0;
            i < plan.stops.length;
            i++
        ) {

            setStatus(
                `Adding stop ${i + 1} of 5…`
            );


            addStop(
                plan.stops[i],
                i
            );


            await sleep(
                650
            );

        }


        // ==================================================
        // Draw route after markers
        // ==================================================

        setStatus(
            "Connecting the five stops…"
        );


        await sleep(
            650
        );


        drawRoute(
            plan.route.geometry
        );


        // ==================================================
        // Stats
        // ==================================================

        routeStatsElement.innerHTML =
            "";


        const stats =
            document.createElement(
                "div"
            );


        stats.textContent =
            `Walking route · ${plan.route.distance_km} km · about ${plan.route.duration_minutes} min of travel`;


        routeStatsElement.appendChild(
            stats
        );


        // ==================================================
        // DONE
        // ==================================================

        setStatus(
            "Your Toronto AI itinerary is ready ✓"
        );


        button.textContent =
            "Generate Another Route";

    }

    catch (error) {

        console.error(
            "PLAN ERROR:",
            error
        );


        if (
            error.name ===
            "AbortError"
        ) {

            setStatus(
                "Error: AI request timed out after 70 seconds."
            );

        }

        else {

            setStatus(
                `Error: ${error.message}`
            );

        }


        button.textContent =
            "Try Again";

    }

    finally {

        planning =
            false;


        button.disabled =
            false;

    }

}


// ======================================================
// BUTTON
// ======================================================

button.addEventListener(

    "click",

    () => {

        planTrip();

    }

);


// ======================================================
// START
// ======================================================

button.disabled =
    true;


initializeMap();