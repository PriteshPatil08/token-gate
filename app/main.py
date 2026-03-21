from fastapi import FastAPI

app = FastAPI(
    title = "TokenGate",
    description = "Ccost-aware LLM API Gateway",
    version = "1.0.0"
)


@app.get("/health")
async def health_check():
    return {"status":"ok"}