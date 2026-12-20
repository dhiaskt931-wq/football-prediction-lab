"""Entry point for hosting: uvicorn main:app --host 0.0.0.0 --port $PORT

The API lives in api/main.py; it needs api/, src/ and exports/ from this repo.
"""

from api.main import app  # noqa: F401
