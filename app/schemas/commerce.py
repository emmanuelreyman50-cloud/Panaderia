"""Esquemas de contacto y configuración."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ContactRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    message: str = Field(min_length=1, max_length=2000)
    website: str = Field(default="", max_length=200)  # honeypot


class StoreSettingsRequest(BaseModel):
    business_name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    phone: str = Field(default="", max_length=50)
    email: str = Field(default="", max_length=254)
    address: str = Field(default="", max_length=250)
    facebook: str = Field(default="", max_length=300)
    instagram: str = Field(default="", max_length=300)
    whatsapp: str = Field(default="", max_length=300)
