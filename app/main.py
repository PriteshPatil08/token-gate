from fastapi import FastAPI

app = FastAPI(title="TokenGate", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
