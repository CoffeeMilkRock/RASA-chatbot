# app/schemas.py
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict
from datetime import datetime

JsonMap = Dict[str, Any]

class PropertyPayload(BaseModel):
    id: str
    unitId: str

    physical_features: Optional[JsonMap] = None
    design_and_layout: Optional[JsonMap] = None
    living_experience: Optional[JsonMap] = None
    equipment_and_handover_materials: Optional[JsonMap] = None
    legal_and_product_status: Optional[JsonMap] = None

    description: Optional[str] = None
    property_groups: Optional[List[JsonMap]] = None

    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(extra='allow')

class EmbeddingResponse(BaseModel):
    message: str
    unitId: str
    success: bool = True
    additionalProp1: Optional[JsonMap] = None

class CharacterPayload(BaseModel):
    name: str
    character_system_prompt: str
    prompt_variables: Optional[JsonMap] = None

class MsgTemplate(BaseModel):
    role: str
    content: str
    variables: Dict[str, Any]

class CharacterResponse(BaseModel):
    agent: Optional[str] = None
    task: Optional[str] = None
    name: str
    index: int
    model: Optional[str] = None
    type: Optional[str] = None
    temperature: float
    useMemory: bool
    recursionLimit: int
    timeDelay: int
    template: List[MsgTemplate]
    id: str
    created_at: datetime
    updated_at: datetime