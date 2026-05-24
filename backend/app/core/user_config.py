import os
import json
from pydantic import BaseModel
from typing import List, Optional

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_PATH = os.path.join(BACKEND_DIR, "user_config.json")

class ProfileConfig(BaseModel):
    name: str
    master_profile_path: str
    default_resume_pdf: str
    default_resume_tex: str
    default_cover_letter_txt: str

class SearchPreferences(BaseModel):
    keywords: List[str]
    locations: List[str]
    portals: List[str]

class ATSPreferences(BaseModel):
    minimum_score: int
    senior_keywords: List[str]
    exclude_keywords: List[str]
    bfsi_signals: List[str]
    pmo_signals: List[str]
    transformation_signals: List[str]
    gcc_signals: List[str]
    skills: List[str]

class UserConfig(BaseModel):
    profile: ProfileConfig
    search_preferences: SearchPreferences
    ats_preferences: ATSPreferences

def load_user_config() -> UserConfig:
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"User configuration file not found at {CONFIG_PATH}")
    
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    return UserConfig(**data)

user_config = load_user_config()

def get_absolute_path(relative_path: str) -> str:
    """Helper to safely get absolute path from backend root"""
    if os.path.isabs(relative_path):
        return relative_path
    return os.path.join(BACKEND_DIR, relative_path)
