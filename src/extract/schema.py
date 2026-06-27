"""Pydantic-схема записи об участке. Один объект = один участок месторождения."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class GoldContent(BaseModel):
    min_gt: Optional[float] = None   # г/т
    max_gt: Optional[float] = None
    avg_gt: Optional[float] = None


class Coordinates(BaseModel):
    lat: Optional[float] = None      # WGS84, десятичные градусы
    lon: Optional[float] = None
    source_datum: str = "Pulkovo-1942"


class Site(BaseModel):
    name: str
    ore_node: Optional[str] = None                    # рудный узел / площадь
    gold_content: GoldContent = Field(default_factory=GoldContent)
    vein_thickness_m: Optional[list[float]] = None    # мощность жилы [min, max]
    extent_m: Optional[float] = None                  # протяжённость
    forecast_reserves_kg: Optional[float] = None      # прогнозные запасы
    associated_minerals: list[str] = Field(default_factory=list)
    assessment: Optional[str] = None                  # перспективный / бесперспективный
    coordinates: Optional[Coordinates] = None
    source_doc: Optional[str] = None
