"""POST /estimate. Request bodies are never logged or stored."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from lucid_ml.text import strip_pay

from .inputs import clean_location, level_from_title, location_kind, us_cities

MODEL_PATH = Path(os.environ.get("MODEL_PATH", Path(__file__).resolve().parents[2] / "data/processed/model.joblib"))
MIN_WORDS = 50
BASIS = "Advertised pay in US job posts listed from 24 March to 20 April 2024"
log = logging.getLogger("lucid")


class Post(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=20_000)
    location: str | None = Field(default=None, max_length=300)


class Estimate(BaseModel):
    status: str  # "ok" or "outside_us"
    low: int | None = None
    middle: int | None = None
    high: int | None = None
    currency: str = "USD"
    period: str = "year"
    location_used: bool = False
    limited_text: bool = False  # few words: validation showed much weaker results
    basis: str = BASIS


def create_app(model=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.model = model
        if model is None:
            try:
                app.state.model = joblib.load(MODEL_PATH)["model"]
            except Exception as error:  # stay up, so /health can say what is wrong
                log.error("Model could not be loaded: %s", type(error).__name__)
        if app.state.model is not None:
            app.state.cities = us_cities(app.state.model.features.places.get_feature_names_out())
        yield

    app = FastAPI(title="Lucid salary model", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, error: RequestValidationError):
        # FastAPI's default answer repeats the input; name only the fields.
        fields = sorted({str(e["loc"][-1]) for e in error.errors()})
        return JSONResponse({"error": "invalid_request", "fields": fields}, status_code=422)

    @app.get("/health")
    def health():
        ready = app.state.model is not None
        return JSONResponse({"ready": ready}, status_code=200 if ready else 503)

    @app.post("/estimate")
    def estimate(post: Post) -> Estimate:
        if app.state.model is None:
            raise HTTPException(503, "model_unavailable")
        place = clean_location(post.location)
        kind = location_kind(place, app.state.cities)
        if kind == "outside":
            return Estimate(status="outside_us")
        description = strip_pay(post.description)
        row = pd.DataFrame([{
            "title": strip_pay(post.title, keep_level=True), "description": description,
            "location": place, "level": level_from_title(post.title),
        }])
        low, middle, high = (int(round(v, -2)) for v in app.state.model.predict(row)[0])
        return Estimate(status="ok", low=low, middle=middle, high=high, location_used=kind == "us",
                        limited_text=len(description.split()) < MIN_WORDS)

    return app


app = create_app()
