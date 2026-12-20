# football-prediction-lab

A learning project: train my own xG model, rate teams with it, and forecast
Bundesliga matches. It explains and forecasts football and gives NO betting
advice. Bookmaker odds are used only as an accuracy benchmark.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

`requirements.txt` lists the packages I chose. `requirements.lock.txt` has the
exact versions that worked, so the setup can be reproduced.

The full plan is in [CLAUDE.md](CLAUDE.md), progress in [PROGRESS.md](PROGRESS.md).
