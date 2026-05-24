import os
import json
from fastapi import APIRouter, HTTPException
import app.core.user_config as uc

router = APIRouter(prefix="/user-config", tags=["User Config"])

@router.get("/")
async def get_user_config():
    """Returns the current user configuration."""
    if not os.path.exists(uc.CONFIG_PATH):
        raise HTTPException(status_code=404, detail="User config file not found.")
    
    with open(uc.CONFIG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    return data

@router.post("/")
async def update_user_config(new_config: uc.UserConfig):
    """Updates the user configuration on disk and in memory."""
    try:
        # Save to disk
        with open(uc.CONFIG_PATH, "w", encoding="utf-8") as f:
            # Dump to dict first to validate and format properly
            json.dump(new_config.dict(), f, indent=2, ensure_ascii=False)
            
        # Update global memory
        uc.user_config = uc.load_user_config()
        
        return {"status": "success", "message": "User configuration updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update user config: {str(e)}")
