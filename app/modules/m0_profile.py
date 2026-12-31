from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from app.core.config import get_settings

def _strip_text(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value

NonEmptyStr = Annotated[str, BeforeValidator(_strip_text), Field(min_length=1)]

class BrandColours(BaseModel):
    model_config = ConfigDict(extra="ignore")

    primary: NonEmptyStr
    secondary: NonEmptyStr
    accent: NonEmptyStr
    background: NonEmptyStr
    text: NonEmptyStr

class BrandFonts(BaseModel):
    model_config = ConfigDict(extra="ignore")

    heading: NonEmptyStr
    body: NonEmptyStr

class BrandVoice(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tone: list[str]
    do: list[str]
    banned_words: list[str]
    sample_lines: list[str]

class BrandInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: NonEmptyStr
    tagline: NonEmptyStr
    website: NonEmptyStr
    logo: NonEmptyStr
    colours: BrandColours
    fonts: BrandFonts
    voice: BrandVoice

class AudienceSegment(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: NonEmptyStr
    regions: list[str]
    needs: list[str]

class Offer(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: NonEmptyStr
    name: NonEmptyStr
    summar: NonEmptyStr
    price_text: NonEmptyStr

class ApprovedFact(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: NonEmptyStr
    text: NonEmptyStr
    source: NonEmptyStr

class ProductInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    description: NonEmptyStr
    audience: list[AudienceSegment]
    offers: list[Offer]
    approved_facts: list[ApprovedFact]
    brochure: NonEmptyStr

class CTAConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    text: NonEmptyStr
    url: NonEmptyStr

class UTMDefaults(BaseModel):
    model_config = ConfigDict(extra="ignore")

    medium_by_platform: dict[str, str]

class MarketingInfor(BaseModel):
    model_config = ConfigDict(extra="ignore")

    pillars: list[str]
    platforms: list[str]
    cadence_per_week: dict[str, int]
    cta: CTAConfig
    utm_defaults: UTMDefaults

class LeadReplyConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    from_name: NonEmptyStr
    from_email: NonEmptyStr
    subject: NonEmptyStr
    body_template: NonEmptyStr

class AnalyticsThresholds(BaseModel):
    model_config = ConfigDict(extra="ignore")

    min_ctr: float
    max_cpa: float
    min_engagement_rate: float

class AnalyticsConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    thresholds: AnalyticsThresholds
    


    