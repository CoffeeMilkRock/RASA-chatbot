from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, JSON, Float, Boolean, Text, DateTime, func
from .db import Base

class PropertyEmbedding(Base):
    __tablename__ = "property_embeddings"  
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    unit_id: Mapped[str] = mapped_column(String(64), index=True)
    # raw payload snapshot for traceability
    payload: Mapped[dict] = mapped_column(JSON)
    # numeric vector; we store as JSON array for portability
    vector: Mapped[list] = mapped_column(JSON)
    dim: Mapped[int] = mapped_column(Integer)
    
class PromptCharacterConfig(Base):
    __tablename__ = "prompt_character_configs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # uuid or custom
    name: Mapped[str] = mapped_column(String(255), index=True)

    # optional metadata for routing/selection
    agent: Mapped[str | None] = mapped_column(String(128), nullable=True)
    task: Mapped[str | None] = mapped_column(String(128), nullable=True)
    index: Mapped[int] = mapped_column(Integer, default=0)

    model_name: Mapped[str | None] = mapped_column("model", String(128), nullable=True)
    type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    temperature: Mapped[float] = mapped_column(Float, default=0.0)
    use_memory: Mapped[bool] = mapped_column(Boolean, default=True)
    recursion_limit: Mapped[int] = mapped_column(Integer, default=0)
    time_delay: Mapped[int] = mapped_column(Integer, default=0)

    # authoring inputs
    character_system_prompt: Mapped[str] = mapped_column(Text)
    prompt_variables: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # compiled template array: [{role, content, variables}]
    template: Mapped[list] = mapped_column(JSON)

    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
