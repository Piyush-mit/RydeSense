from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime
from pathlib import Path
from fastapi import HTTPException, Query
from demand_predictor import DemandPredictor
from predictor import TripPredictor

predictor: TripPredictor | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global predictor
    print("Loading Fare & Duration XGBoost models...")
    predictor = TripPredictor()
    print("All models loaded and ready.")
    yield
    predictor = None


app = FastAPI(title="NYC Trip Fare & Duration API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TripRequest(BaseModel):
    pickup_lat: float = Field(..., ge=40.50, le=41.00, examples=[40.7580])
    pickup_lon: float = Field(..., ge=-74.30, le=-73.65, examples=[-73.9855])
    dropoff_lat: float = Field(..., ge=40.50, le=41.00, examples=[40.7074])
    dropoff_lon: float = Field(..., ge=-74.30, le=-73.65, examples=[-74.0113])
    departure_datetime: str = Field(..., examples=["2016-03-16T09:00:00"])
    passenger_count: int = Field(default=1, ge=1, le=6)
    step_minutes: int = Field(default=30, ge=15, le=60)


@app.get("/health")
def health():
    return {"status": "ok", "models_loaded": predictor is not None}


@app.post("/predict/trip")
def predict_trip(req: TripRequest):
    return predictor.estimate_trip(
        pickup_lat=req.pickup_lat,
        pickup_lon=req.pickup_lon,
        dropoff_lat=req.dropoff_lat,
        dropoff_lon=req.dropoff_lon,
        departure_datetime=req.departure_datetime,
        passenger_count=req.passenger_count,
        step_minutes=req.step_minutes,
    )

# Initialize alongside your existing predictor
DEMAND_MODEL_DIR = Path(__file__).resolve().parents[2] / "DemandPrediction" / "models"
demand_predictor = DemandPredictor(DEMAND_MODEL_DIR)


@app.get("/predict/demand")
def predict_demand(
    departure_datetime: str = Query(
        ...,
        description="ISO 8601 datetime string, e.g. 2016-03-18T19:00:00",
    )
):
    try:
        dt = datetime.fromisoformat(departure_datetime)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid departure_datetime format. Use ISO 8601.")

    return demand_predictor.predict_for_datetime(dt)