from contextlib import asynccontextmanager

import torch
from api.cards import cards_router
from api.scan import scan_router
from database.connection import engine
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from services.ai import AIModels

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting the application...")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    
    app.state.device = device
    app.state.ai_models = AIModels(device=device)

    yield

    await engine.dispose()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scan_router)
app.include_router(cards_router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000)
