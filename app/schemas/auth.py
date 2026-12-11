"""Esquemas de entrada de la API (validación estructural)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AdminSetupRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    password_confirm: str = Field(min_length=1, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class RecoveryResetRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    recovery_code: str = Field(min_length=1, max_length=40)
    new_password: str = Field(min_length=1, max_length=128)
    new_password_confirm: str = Field(min_length=1, max_length=128)


class RecoveryCodeRegenerateRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
