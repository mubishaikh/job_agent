import sys
import asyncio

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.jobs import router as jobs_router
from app.api.settings_api import router as settings_router
from app.api.user_config_api import router as user_config_router
from app.api.agent_mapping_api import router as agent_mapping_router

app = FastAPI(title="GCC AI Career Operating System API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs_router)
app.include_router(settings_router)
app.include_router(user_config_router)
app.include_router(agent_mapping_router)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
