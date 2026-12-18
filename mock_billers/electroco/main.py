"""PLACEHOLDER for electroco mock biller. Owner: B replaces this with the real contract."""

from fastapi import FastAPI

app = FastAPI(title="electroco mock")


@app.get("/health")
def health():
    return {"status": "ok", "biller": "electroco"}
