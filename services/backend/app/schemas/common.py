"""Shared schema primitives."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

LanguageCode = Literal["kn", "en", "hi"]
LanguageRequest = Literal["kn", "en", "hi", "auto"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    detail: str
    code: str | None = None


class PageField(BaseModel):
    """Field metadata sent by the extension. Never contains full page HTML."""

    field_id: str = Field(min_length=1, max_length=80)
    label: str = Field(default="", max_length=200)
    type: str = Field(default="text", max_length=24)
    name: str | None = Field(default=None, max_length=120)
    id: str | None = Field(default=None, max_length=120)
    placeholder: str | None = Field(default=None, max_length=200)
    aria_label: str | None = Field(default=None, max_length=200)
    required: bool = False
    options: list[str] = Field(default_factory=list, max_length=60)
    help_text: str | None = Field(default=None, max_length=400)
    current_value: str | None = Field(default=None, max_length=300)
    autocomplete: str | None = Field(default=None, max_length=120)
    visible: bool = True

    @property
    def display_label(self) -> str:
        return (
            self.label
            or self.aria_label
            or self.placeholder
            or self.name
            or self.id
            or "Unnamed field"
        ).strip()


class PageContext(BaseModel):
    url: str = Field(default="", max_length=2048)
    title: str = Field(default="", max_length=300)
    headings: list[str] = Field(default_factory=list, max_length=20)
    fields: list[PageField] = Field(default_factory=list, max_length=120)
