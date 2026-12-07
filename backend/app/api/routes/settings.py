import time

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.dependencies import DB, Identity
from app.llm.gateway import GatewayError, LLMGateway
from app.llm.schemas import ConnectionResult, LLMSettingsInput
from app.services.llm_settings import resolve_config, safe_settings, save_settings

router = APIRouter(prefix="/settings/llm", tags=["LLM settings"])


@router.get("")
def get_settings(db: DB, identity: Identity):
    return safe_settings(db, identity[0].id)


@router.put("")
def update_settings(data: LLMSettingsInput, db: DB, identity: Identity):
    return save_settings(db, identity[0].id, data)


class Ping(BaseModel):
    ok: bool


@router.post("/test", response_model=ConnectionResult)
def test_connection(db: DB, identity: Identity):
    config = resolve_config(db, identity[0].id)
    start = time.monotonic()
    try:
        result = LLMGateway(config).invoke('Return the JSON object {"ok":true}.', {}, Ping)
        return ConnectionResult(ok=result.ok, latency_ms=int((time.monotonic() - start) * 1000))
    except GatewayError as error:
        return ConnectionResult(
            ok=False, latency_ms=int((time.monotonic() - start) * 1000), error_code=str(error)
        )
