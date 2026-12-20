r"""The web app's API. Start it:  .venv\Scripts\python -m uvicorn main:app --reload --port 8001

It only reads the exported files (exports/dashboard/<league>/*.json and
exports/xg_model_a/), so it can be hosted without the private data/ folder.
"""

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from api import data, settings, xg_service

app = FastAPI(title="football-prediction-lab API", version="1",
              description="Bundesliga xG and match forecasts. Forecasts only, no betting advice.")  # fmt: skip
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type"])  # fmt: skip


@app.exception_handler(data.ExportMissing)
def export_missing(_, error: data.ExportMissing):
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.get("/health")
def health():
    index = data.load("index")
    return {"status": "ok"} | data.header(index)


@app.get("/api/forecasts")
def forecasts():
    return data.load("forecasts")


def _teams() -> dict:
    return data.load("teams")


@app.get("/api/teams")
def teams():
    t = _teams()
    rows = [{k: team[k] for k in ["team", "slug", "rating", "form"]} for team in t["teams"]]
    return data.header(t) | {"explain": t["explain"], "teams": rows}


@app.get("/api/teams/{slug}/ratings")
def team_ratings(slug: str):
    t = _teams()
    for team in t["teams"]:
        if team["slug"] == slug:
            return data.header(t) | {"team": team["team"], "slug": slug, "rating": team["rating"],
                                     "history": team["history"]}  # fmt: skip
    raise HTTPException(404, f"Unknown team '{slug}'. See /api/teams for the slugs.")


@app.get("/api/luck")
def luck():
    """Points vs expected points (from xG): above 0 = more points than the chances were worth."""
    t = _teams()
    rows = [{"team": team["team"], "slug": team["slug"]} | team["season"] for team in t["teams"]]
    rows.sort(key=lambda r: -r["points_minus_xpoints"])
    return data.header(t) | {"explain": t["explain"], "teams": rows}


@app.get("/api/accuracy")
def accuracy():
    return data.load("accuracy")


class Shot(BaseModel):
    """One shot on a 120 x 80 pitch, attacking towards x = 120 (goal centre 120, 40)."""

    x: float = Field(ge=0, le=120)
    y: float = Field(ge=0, le=80)
    body: Literal["Foot", "Head", "Other"] = "Foot"
    technique: str = "Normal"
    situation: str = "open play"
    assist: str = "none"
    first_time: bool = False
    under_pressure: bool = False
    penalty: bool = False


@app.get("/api/xg/options")
def xg_options():
    return xg_service.options()


@app.post("/api/xg")
def shot_xg(shot: Shot):
    try:
        return xg_service.calculate(shot.model_dump())
    except ValueError as error:  # e.g. an unknown technique
        raise HTTPException(400, str(error)) from error
