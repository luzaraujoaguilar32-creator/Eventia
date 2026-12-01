from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import settings
from backend.auth.router import router as auth_router

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)

@app.get("/health")
def health():
    return {"status": "ok", "application": settings.app_name}

@app.get("/")
def root():
    return {"message": "API de Eventia", "docs": "/docs"}
import os
from datetime import datetime, timezone
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.config import settings
from backend.database import mongo_db
from backend.auth.router import router as auth_router
from backend.auth.security import get_current_user
from ai.provider import AIProvider
from mcp_client.client import run_mcp_flow_for_message

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)

ai_provider = AIProvider(
    api_key=os.getenv("AI_API_KEY", ""),
    model=os.getenv("AI_MODEL", "gemini-2.5-flash"),
)


class ChatMessageRequest(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok", "application": settings.app_name}


@app.get("/")
def root():
    return {"message": "API de Eventia", "docs": "/docs"}


@app.post("/chat/message")
async def chat_message(
    payload: ChatMessageRequest,
    current_user: dict = Depends(get_current_user),
):
    tool_results = await run_mcp_flow_for_message(
        message=payload.message,
        user_id=current_user["id"],
    )
    reply = await ai_provider.answer(
        message=payload.message,
        tool_results=tool_results,
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    mongo_db["chat_history"].insert_many([
        {
            "user_id": current_user["id"],
            "role": "user",
            "content": payload.message,
            "created_at": now_iso,
        },
        {
            "user_id": current_user["id"],
            "role": "assistant",
            "content": reply,
            "tools_used": [t["tool"] for t in tool_results],
            "created_at": now_iso,
        },
    ])

    return {
        "reply": reply,
        "tools_used": [t["tool"] for t in tool_results],
        "tool_results": tool_results,
    }