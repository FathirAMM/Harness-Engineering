from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

load_dotenv()

from agents import MODEL_NAME, MissingAPIKey  # noqa: E402
from graph import run_support_system  # noqa: E402

app = FastAPI(title="Harness Engineering Multi-Agent Demo")

BASE_DIR = Path(__file__).resolve().parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    route: str
    answer: str
    trace: list[str]


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/api/chat", response_model=ChatResponse)
def chat(data: ChatRequest):
    # A plain 'def' runs in FastAPI's thread pool, so slow LLM calls
    # don't block other requests (the old 'async def' did).
    message = data.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Please enter a question.")
    try:
        return run_support_system(message)
    except MissingAPIKey as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:  # LLM/network errors
        raise HTTPException(status_code=502, detail=f"The AI service failed: {exc}")


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8080, reload=True)
