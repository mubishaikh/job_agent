from fastapi import APIRouter
from pydantic import BaseModel
from app.core import config
from app.utils.llm_router import llm_router
import os

router = APIRouter(prefix="/settings", tags=["Settings"])

class SettingsUpdate(BaseModel):
    GEMINI_API_KEY: str | None = None
    OLLAMA_HOST: str | None = None
    OPENCLAW_API_KEY: str | None = None

@router.get("/")
async def get_settings():
    # Mask API keys for security
    gemini_key = config.settings.GEMINI_API_KEY
    openclaw_key = config.settings.OPENCLAW_API_KEY
    
    masked_gemini = f"***{gemini_key[-4:]}" if gemini_key and len(gemini_key) > 4 else ("" if not gemini_key else "***")
    masked_openclaw = f"***{openclaw_key[-4:]}" if openclaw_key and len(openclaw_key) > 4 else ("" if not openclaw_key else "***")
    
    return {
        "GEMINI_API_KEY": masked_gemini,
        "OLLAMA_HOST": config.settings.OLLAMA_HOST,
        "OPENCLAW_API_KEY": masked_openclaw
    }

@router.post("/")
async def update_settings(req: SettingsUpdate):
    updates = {}
    
    if req.GEMINI_API_KEY is not None:
        # If it's masked, user didn't change it or submitted the masked version
        if not req.GEMINI_API_KEY.startswith("***"):
            updates["GEMINI_API_KEY"] = req.GEMINI_API_KEY
            
    if req.OLLAMA_HOST is not None:
        updates["OLLAMA_HOST"] = req.OLLAMA_HOST
        
    if req.OPENCLAW_API_KEY is not None:
        if not req.OPENCLAW_API_KEY.startswith("***"):
            updates["OPENCLAW_API_KEY"] = req.OPENCLAW_API_KEY
            
    if updates:
        config.update_env_file(updates)
        llm_router.reload_config()
        
    return {"status": "success", "message": "Settings updated successfully."}
