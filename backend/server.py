import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger: logging.Logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ.get("MONGO_URL")
if not mongo_url:
    raise RuntimeError("MONGO_URL environment variable is not set")

db_name = os.environ.get("DB_NAME")
if not db_name:
    raise RuntimeError("DB_NAME environment variable is not set")

client: AsyncIOMotorClient = AsyncIOMotorClient(mongo_url)
db = client[db_name]

# Create the main app without a prefix
app: FastAPI = FastAPI()

# Create a router with the /api prefix
api_router: APIRouter = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore MongoDB's _id field

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root() -> Dict[str, str]:
    return {"message": "Hello World"}


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate) -> StatusCheck:
    status_dict: Dict[str, Any] = input.model_dump()
    status_obj: StatusCheck = StatusCheck(**status_dict)

    doc: Dict[str, Any] = status_obj.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()

    try:
        await db.status_checks.insert_one(doc)
    except Exception as e:
        logger.error("Failed to insert status check: %s", e)
        raise HTTPException(status_code=503, detail="Database write failed")

    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks() -> List[StatusCheck]:
    try:
        status_checks: List[Dict[str, Any]] = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    except Exception as e:
        logger.error("Failed to read status checks: %s", e)
        raise HTTPException(status_code=503, detail="Database read failed")

    for check in status_checks:
        if isinstance(check.get("timestamp"), str):
            try:
                check["timestamp"] = datetime.fromisoformat(check["timestamp"])
            except (ValueError, TypeError) as e:
                logger.warning("Skipping malformed timestamp in record %s: %s", check.get("id"), e)
                check["timestamp"] = datetime.now(timezone.utc)

    return status_checks


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client() -> None:
    client.close()
