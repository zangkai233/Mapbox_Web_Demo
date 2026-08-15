# AI Travel Planner Demo 🗺️✨

A full-stack AI travel planning demo built with **FastAPI**, **DeepSeek**, and **Mapbox**.

The application uses AI to generate a personalized Toronto itinerary, selects suitable attractions, optimizes the route, and displays the final travel plan on an interactive map.

---

## Demo Overview

The pipeline:

```
User Preference
        ↓
FastAPI Backend
        ↓
DeepSeek AI
        ↓
Generate 5 Attractions
        ↓
Mapbox Optimization API
        ↓
Optimized Route
        ↓
Mapbox Interactive Map
```

---

## Features

- 🤖 AI-generated travel recommendations
- 📍 Toronto attraction planning
- 🗺️ Mapbox interactive visualization
- 🚗 Route optimization
- 📌 Five-stop itinerary generation
- ⚡ FastAPI backend API
- 🔐 Environment variable API key management

---

## Tech Stack

### Backend

- Python
- FastAPI
- Uvicorn
- HTTPX
- python-dotenv

### AI

- DeepSeek API

### Map

- Mapbox Maps API
- Mapbox Optimization API

### Frontend

- HTML
- CSS
- JavaScript
- Mapbox GL JS

---

## Project Structure

```
mapbox_demo/

├── main.py
├── requirements.txt
├── .env
├── README.md
│
└── static/
    ├── index.html
    ├── style.css
    └── script.js
```

---

## Installation

Clone the repository:

```bash
git clone <your-repository-url>

cd mapbox_demo
```

Create virtual environment:

```bash
python3 -m venv .venv
```

Activate:

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Environment Setup

Create a `.env` file:

```env
DEEPSEEK_API_KEY=your_deepseek_key
MAPBOX_TOKEN=your_mapbox_token
```

Example:

```
DEEPSEEK_API_KEY=********
MAPBOX_TOKEN=********
```

Never commit `.env` to GitHub.

Add:

```
.env
.venv/
__pycache__/
```

to `.gitignore`.

---

## Run Application

Start FastAPI:

```bash
uvicorn main:app --reload --port 8000
```

Open:

```
http://127.0.0.1:8000
```

API documentation:

```
http://127.0.0.1:8000/docs
```

---

## How It Works

### 1. User Input

Example:

```
I am visiting Toronto for the first time.
I like architecture, museums, local food and city views.
```

---

### 2. DeepSeek Generates Plan

The AI selects attractions:

Example:

```
1. Casa Loma
2. Royal Ontario Museum
3. University of Toronto
4. Kensington Market
5. CN Tower
```

---

### 3. Backend Validates Locations

The backend maps attraction IDs to trusted coordinates.

Example:

```json
{
"name": "CN Tower",
"lat": 43.6426,
"lng": -79.3871
}
```

---

### 4. Mapbox Optimizes Route

Mapbox calculates:

- Best visiting order
- Route geometry
- Distance
- Estimated travel time

---

### 5. Frontend Displays

The user sees:

- Attraction markers
- Route line
- Optimized itinerary

---

## Example API Response

```json
{
"title": "Toronto First Trip",
"stops": [
    {
        "name": "Casa Loma",
        "lat": 43.678,
        "lng": -79.4094
    },
    {
        "name": "CN Tower",
        "lat": 43.6426,
        "lng": -79.3871
    }
],
"route": {
    "distance_km": 7.5,
    "duration_minutes": 90
}
}
```

---

## Security

API keys are stored using environment variables.

The backend keeps:

- DeepSeek secret key

The frontend only uses:

- Public Mapbox token

Secret keys should never be exposed in client-side code.

---

## Current Limitations

This project is currently a prototype.

Future improvements:

- Real-time attraction search
- Restaurant recommendations
- Hotel recommendations
- Weather-aware planning
- Multi-city support
- User accounts
- Saved trips
- PostgreSQL database
- React + TypeScript frontend
- Native iOS app with SwiftUI + Mapbox SDK

---

## Future Architecture

The long-term architecture:

```
              SwiftUI iOS App
                    |
                    |
React Web App ---- FastAPI ---- PostgreSQL
                    |
                    |
              DeepSeek + Mapbox
```

The same AI travel backend can support multiple clients.

---

## Project Status

🚧 Prototype / Proof of Concept

Goal:

```
AI Planning
+
Route Optimization
+
Interactive Map Visualization
```
