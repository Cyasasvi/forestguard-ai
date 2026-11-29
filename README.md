# 🌿 ForestGuard AI

> Satellite-based forest monitoring with deforestation detection, NDVI health analysis, and fire-risk prediction — powered by FastAPI, React, and machine learning.

---

## Table of Contents
- [Features](#features)
- [Architecture](#architecture)
- [Quick Start (Local)](#quick-start-local)
  - [Backend](#backend-setup)
  - [ML Training](#ml-training)
  - [Frontend](#frontend-setup)
- [Environment Variables](#environment-variables)
- [Google Earth Engine](#google-earth-engine-optional)
- [API Reference](#api-reference)
- [Deploy to Production](#deploy-to-production)
  - [Backend → Render](#backend--render)
  - [Frontend → Vercel](#frontend--vercel)
- [Project Structure](#project-structure)

---

## Features

| Module | Capability |
|--------|-----------|
| 🛰️ **Satellite Data** | Sentinel-2 SR via Google Earth Engine (falls back to realistic synthetic data) |
| 🌿 **NDVI Analysis** | Yearly NDVI, EVI, NBR composites 2018–2026; deforestation alert if change > -10% |
| 🔥 **Fire Risk** | XGBoost regression (heuristic fallback) using temp, humidity, wind, rain, slope |
| 🤖 **ML Pipeline** | Random Forest (forest-loss), XGBoost (fire risk), Prophet (NDVI forecasting) |
| 🗄️ **Database** | MongoDB with 2dsphere index (in-memory fallback when `MONGO_URL` unset) |
| 🔐 **Auth** | JWT-based register/login, all data endpoints protected |
| 🗺️ **Frontend** | Leaflet map click-to-select, NDVI Recharts line chart, fire-risk badge, recommendations |

---

## Architecture

```
forestguard-ai/
├── backend/          FastAPI REST API (Python 3.11+)
│   ├── app/
│   │   ├── main.py       Entry point, lifespan, CORS
│   │   ├── config.py     Pydantic settings / .env
│   │   ├── auth.py       JWT helpers
│   │   ├── database.py   MongoDB + in-memory fallback
│   │   ├── gee_client.py Google Earth Engine NDVI client
│   │   ├── ml_models.py  Model loader + prediction helpers
│   │   ├── models.py     Pydantic schemas
│   │   └── routes.py     All route handlers
│   └── models/           Trained model files (joblib)
├── frontend/         React 18 + Vite + Tailwind CSS
│   └── src/
│       ├── App.jsx
│       ├── api/client.js      Axios wrapper + JWT injection
│       ├── components/        ForestMap, NDVIChart, WeatherForm, StatusBadge
│       └── pages/             AuthPage, Dashboard
├── ml/               Model training pipeline
│   ├── train.py              RF + XGBoost + Prophet
│   └── data/samples.csv      Auto-generated if missing
└── gee/              Google Earth Engine scripts
    └── export_sentinel.py    Yearly Sentinel-2 export to Drive
```

---

## Quick Start (Local)

### Prerequisites
- Python 3.11+
- Node.js 18+
- (Optional) MongoDB 7+
- (Optional) Google Earth Engine account

---

### Backend Setup

```bash
cd forestguard-ai/backend

# Create virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Configure (optional — runs in demo mode without any .env)
cp .env.example .env          # edit as needed

# Start the API server
uvicorn app.main:app --reload --port 8000
```

API is available at **http://localhost:8000**  
Interactive docs at **http://localhost:8000/docs**

---

### ML Training

```bash
cd forestguard-ai/ml

# Install ML deps (Prophet takes a few minutes)
pip install -r requirements.txt

# Run training pipeline
# - Generates synthetic samples.csv if missing
# - Trains RF, XGBoost, Prophet
# - Saves models to backend/models/
# - Prints accuracy, F1, MAE, R²
python train.py
```

After training, the backend will automatically load the XGBoost fire-risk model.

---

### Frontend Setup

```bash
cd forestguard-ai/frontend

npm install

# Start Vite dev server (proxies /api → localhost:8000)
npm run dev
```

Open **http://localhost:5173** — register, click the map, fill weather inputs.

---

## Environment Variables

Create `backend/.env`:

```dotenv
# Auth
SECRET_KEY=your-very-long-random-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# MongoDB (omit to use in-memory store)
MONGO_URL=mongodb://localhost:27017
MONGO_DB=forestguard

# Google Earth Engine (omit to use synthetic data)
GEE_PROJECT=your-gee-project-id
GEE_SERVICE_ACCOUNT=forestguard@your-project.iam.gserviceaccount.com
GEE_KEY_FILE=/path/to/service-account-key.json

# CORS
CORS_ORIGINS=http://localhost:5173,https://your-vercel-app.vercel.app
```

---

## Google Earth Engine (Optional)

The app works in full demo mode without GEE. To enable live satellite data:

1. Register at [earthengine.google.com](https://earthengine.google.com/)
2. Create a Cloud project, enable the Earth Engine API
3. Create a service account with Earth Engine User role
4. Download the JSON key
5. Set `GEE_PROJECT`, `GEE_SERVICE_ACCOUNT`, `GEE_KEY_FILE` in `.env`

To export Sentinel-2 composites to Google Drive:

```bash
pip install earthengine-api
earthengine authenticate
python gee/export_sentinel.py 2020 2021 2022
```

---

## API Reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET`  | `/health` | No | Server health check |
| `POST` | `/register` | No | Register user, returns JWT |
| `POST` | `/login` | No | Login, returns JWT |
| `POST` | `/forest-health` | JWT | NDVI series + deforestation alert |
| `POST` | `/fire-risk` | JWT | Fire-risk probability + recommendations |
| `GET`  | `/history` | JWT | User's past queries |

### POST /forest-health
```json
{ "lat": 11.4, "lon": 76.7 }
```
Response includes `ndvi_series`, `latest_ndvi`, `status`, `ndvi_change_2018`, `deforestation_alert`, `source`.

### POST /fire-risk
```json
{ "lat": 11.4, "lon": 76.7, "temp": 38, "humidity": 30, "wind": 40, "rain": 10, "slope": 20 }
```
Response includes `risk_probability`, `level` (Low/Medium/High), `recommendations`, `model_used`.

---

## Deploy to Production

### Backend → Render

1. Push `forestguard-ai/backend/` to a GitHub repository
2. Create a new **Web Service** on [render.com](https://render.com)
3. Settings:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables in the Render dashboard:
   ```
   SECRET_KEY=<random 32+ chars>
   MONGO_URL=<your Atlas connection string>
   CORS_ORIGINS=https://your-app.vercel.app
   ```
5. For **MongoDB**, use [MongoDB Atlas](https://cloud.mongodb.com) free tier — paste the SRV connection string as `MONGO_URL`.

---

### Frontend → Vercel

1. Push `forestguard-ai/frontend/` to GitHub
2. Import the repo on [vercel.com](https://vercel.com)
3. Framework: **Vite**; Root: `frontend/`
4. Add environment variable:
   ```
   VITE_API_URL=https://your-render-service.onrender.com
   ```
5. Update `src/api/client.js` to use `import.meta.env.VITE_API_URL` as the base URL for production.

> **Tip**: Render's free tier spins down after 15 min of inactivity. Consider adding an uptime monitor or upgrading to the \$7/month plan.

---

## Running the GEE Export Script

```bash
cd gee
pip install earthengine-api
earthengine authenticate    # opens browser for OAuth

# Export all years (2018-2026) for Nilgiris, India
python export_sentinel.py

# Export specific years
python export_sentinel.py 2022 2023 2024
```

Files appear in your Google Drive under `ForestGuard_Exports/`.

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Backend | FastAPI, Uvicorn, Pydantic v2, python-jose, passlib/bcrypt |
| Database | MongoDB (motor async) / in-memory fallback |
| ML | scikit-learn (Random Forest), XGBoost, Prophet, joblib |
| Satellite | Google Earth Engine Python API, Sentinel-2 SR Harmonized |
| Frontend | React 18, Vite, Tailwind CSS, Leaflet / React-Leaflet, Recharts |
| Auth | JWT (HS256), OAuth2PasswordBearer |

---

## License

MIT © ForestGuard AI Contributors
