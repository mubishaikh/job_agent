import os
import json
from pydantic import BaseModel
from typing import Dict, Literal

ProviderType = Literal["gemini", "ollama", "openclaw"]

class TaskMapping(BaseModel):
    primary: ProviderType
    fallback: ProviderType

class AgentMapping(BaseModel):
    task_mappings: Dict[str, TaskMapping]
    models: Dict[ProviderType, str]

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPPING_PATH = os.path.join(BACKEND_DIR, "agent_mapping.json")

def load_agent_mapping() -> AgentMapping:
    if not os.path.exists(MAPPING_PATH):
        # Default mapping
        return AgentMapping(
            task_mappings={
                "orchestration": TaskMapping(primary="gemini", fallback="ollama"),
                "complex_reasoning": TaskMapping(primary="gemini", fallback="ollama"),
                "parsing": TaskMapping(primary="ollama", fallback="gemini"),
                "structuring": TaskMapping(primary="ollama", fallback="gemini")
            },
            models={
                "gemini": "gemini-2.5-pro",
                "ollama": "gemma4:e4b",
                "openclaw": "openclaw-1.0"
            }
        )
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return AgentMapping(**data)

agent_mapping = load_agent_mapping()
