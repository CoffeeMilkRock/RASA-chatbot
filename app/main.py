from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from typing import List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from .settings import settings
from .db import Base, engine, get_session
from .models import PropertyEmbedding, PromptCharacterConfig
from .schemas import PropertyPayload, EmbeddingResponse
from .schemas import CharacterPayload, CharacterResponse, MsgTemplate
from .utils import payload_to_corpus
from .embedding import MinHashEmbedder


app = FastAPI(title=settings.APP_NAME, version="2.0.0")


# CORS
app.add_middleware(
CORSMiddleware,
allow_origins=settings.ALLOW_ORIGINS,
allow_methods=["*"],
allow_headers=["*"],
)


# create tables on startup
@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# choose embedding backend (swap with STEmbedder if needed)
embedder = MinHashEmbedder(dim=256)


# app/main.py (replace the handler body that returns EmbeddingResponse)
@app.get("/", response_model=dict)
async def root():
    return {"is": "Running"}
@app.put("/api/v2/property/embedding", response_model=EmbeddingResponse)
async def update_property_embedding(payload: PropertyPayload, session: AsyncSession = Depends(get_session)):
    corpus = payload_to_corpus(payload.model_dump())
    vector = embedder.encode(corpus)

    result = await session.execute(select(PropertyEmbedding).where(PropertyEmbedding.id == payload.id))
    row = result.scalar_one_or_none()

    if row is None:
        row = PropertyEmbedding(
            id=payload.id,
            unit_id=payload.unitId,
            payload=payload.dict(),
            vector=vector,
            dim=len(vector),
        )
        session.add(row)
        action = "created"
    else:
        row.unit_id = payload.unitId
        row.payload = payload.dict()
        row.vector = vector
        row.dim = len(vector)
        action = "updated"

    await session.commit()

    return EmbeddingResponse(
        message=f"Embedding {action} successfully for id {payload.id}",
        unitId=payload.unitId,
        success=True,
        additionalProp1={"id": payload.id, "dim": len(vector)}
    )

@app.post("/api/v2/property/embedding", response_model=EmbeddingResponse)
async def create_property_embedding(payload: PropertyPayload, session: AsyncSession = Depends(get_session)):
    corpus = payload_to_corpus(payload.model_dump())
    vector = embedder.encode(corpus)

    result = await session.execute(select(PropertyEmbedding).where(PropertyEmbedding.id == payload.id))
    row = result.scalar_one_or_none()

    if row is None:
        row = PropertyEmbedding(
            id=payload.id,
            unit_id=payload.unitId,
            payload=payload.dict(),
            vector=vector,
            dim=len(vector),
        )
        session.add(row)
        action = "created"
    else:
        return EmbeddingResponse(
            message=f"Embedding already exists for id {payload.id}. Use PUT to update.",
            unitId=payload.unitId,
            success=False,
            additionalProp1={"id": payload.id}
        )
        

    await session.commit()

    return EmbeddingResponse(
        message=f"Embedding {action} successfully for id {payload.id}.",
        unitId=payload.unitId,
        success=True,
        additionalProp1={"id": payload.id, "dim": len(vector)}
    )

@app.delete("/api/v2/property/embedding/{property_id}", response_model=EmbeddingResponse)
async def delete_property_embedding(property_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(PropertyEmbedding).where(PropertyEmbedding.id == property_id))
    row = result.scalar_one_or_none()

    if row is None:
        return EmbeddingResponse(
            message=f"No embedding found for id {property_id}.",
            unitId="",
            success=False,
            additionalProp1={"id": property_id}
        )
    
    await session.delete(row)
    await session.commit()

    return EmbeddingResponse(
        message=f"Embedding deleted successfully for id {property_id}",
        unitId=row.unit_id,
        success=True,
        additionalProp1={"id": property_id}
    )

# def _build_template_from_authoring(system_prompt: str, variables: Optional[dict]) -> list[dict]:
#     return [{
#         "role": "system",
#         "content": system_prompt or "",
#         "variables": variables or {}
#     }]

# @app.post("/api/v2/prompt-config/agent/character", response_model=CharacterPayload)
# async def create_character(payload: CharacterPayload, session: AsyncSession = Depends(get_session)):
    
#     cfg_id = payload.id or uuid.uuid4().hex

#     # fetch existing
#     res = await session.execute(
#         select(PromptCharacterConfig).where(PromptCharacterConfig.id == cfg_id)
#     )
#     row = res.scalar_one_or_none()

#     # decide template
#     template_list = (
#         [t.model_dump() for t in payload.template] if payload.template
#         else _build_template_from_authoring(payload.character_system_prompt, payload.prompt_variables)
#     )

#     if row is None:
#     response = CharacterResponse(
#         agent="property_agent",
#         task="property_analysis",
#         name=payload.name,
#         index=0,
#         model="gpt-4",
#         type="chat",
#         temperature=0.7,
#         useMemory=True,
#         recursionLimit=3,
#         timeDelay=0,
#         template=template,
#         id="char_" + payload.name.lower().replace(" ", "_"),
#         created_at=datetime.utcnow(),
#         updated_at=datetime.utcnow()
#     )
#     return response

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}