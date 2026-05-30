from __future__ import annotations
from pydantic import BaseModel, Field
class ActionRequest(BaseModel): action: str = Field(min_length=1)
class CommandRequest(BaseModel): command: str = Field(min_length=1)
class ResetRequest(BaseModel): confirm: str
