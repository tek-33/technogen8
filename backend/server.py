from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List
import uuid
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI(title="TechnoDonate API")
api_router = APIRouter(prefix="/api")


# ---------- Models ----------
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


class MessageCreate(BaseModel):
    nickname: str = Field(..., min_length=1, max_length=30)
    message: str = Field(..., min_length=1, max_length=200)

    @field_validator("nickname", "message")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()


class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    nickname: str
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ---------- Default routes ----------
@api_router.get("/")
async def root():
    return {"message": "TechnoDonate API live"}


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_obj = StatusCheck(**input.model_dump())
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.status_checks.insert_one(doc)
    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    for c in status_checks:
        if isinstance(c['timestamp'], str):
            c['timestamp'] = datetime.fromisoformat(c['timestamp'])
    return status_checks


# ---------- TechnoDonate routes ----------
@api_router.post("/messages", response_model=Message)
async def create_message(payload: MessageCreate):
    if not payload.nickname or not payload.message:
        raise HTTPException(status_code=400, detail="nickname and message required")
    msg = Message(nickname=payload.nickname, message=payload.message)
    await db.messages.insert_one(msg.model_dump())
    return msg


@api_router.get("/messages", response_model=List[Message])
async def list_messages():
    docs = await db.messages.find({}, {"_id": 0}).sort("timestamp", 1).to_list(2000)
    return docs


@api_router.delete("/messages")
async def delete_all_messages():
    result = await db.messages.delete_many({})
    return {"deleted": result.deleted_count}


@api_router.get("/messages/count")
async def message_count():
    total = await db.messages.count_documents({})
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    today = await db.messages.count_documents({"timestamp": {"$gte": today_start}})
    return {"total": total, "today": today}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
