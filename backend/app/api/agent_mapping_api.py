import os
import json
from fastapi import APIRouter, HTTPException
import app.core.agent_mapping as am
from app.utils.llm_router import llm_router

router = APIRouter(prefix="/agent-mapping", tags=["Agent Mapping"])

@router.get("/")
async def get_agent_mapping():
    """Returns the current agent to model mapping configuration."""
    if not os.path.exists(am.MAPPING_PATH):
        # Return default if not exists
        return am.agent_mapping.dict()
    
    with open(am.MAPPING_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    return data

@router.post("/")
async def update_agent_mapping(new_mapping: am.AgentMapping):
    """Updates the agent mapping on disk and in memory."""
    try:
        # Save to disk
        with open(am.MAPPING_PATH, "w", encoding="utf-8") as f:
            json.dump(new_mapping.dict(), f, indent=2, ensure_ascii=False)
            
        # Update global memory
        am.agent_mapping = am.load_agent_mapping()
        
        # Also reload the LLM router to apply model name changes if any
        llm_router.reload_config()
        
        return {"status": "success", "message": "Agent mapping updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update agent mapping: {str(e)}")
