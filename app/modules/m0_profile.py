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

class MarketingInfo(BaseModel):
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

class BrandProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")

    brand_id: NonEmptyStr
    brand: BrandInfo
    product: ProductInfo
    marketing: MarketingInfo
    lead_reply: LeadReplyConfig
    analytics: AnalyticsConfig

@dataclass
class ProfileValidationResult:
    ok: bool
    brand_id: str
    profile: BrandProfile | None = None
    errors: list[str] = field(default_factory=list)
    asset_status: dict[str, bool] = field(default_factory=list)

_PROFILE_CACHE: dict[tuple[str, str], tuple[float, BrandProfile, dict[str, bool]]] = {}
_FONT_EXTENSIONS = (".ttf", ".otf", ".woff", ".woff2")

def clear_cache() -> None:
    _PROFILE_CACHE.clear()


def list_brands(brands_dir: Path | None = None) -> list[str]:
    base = brands_dir or get_settings().brands_path
    if not base.exists():
        return []
    return sorted(
        entry.name
        for entry in base.iterdir()
        if entry.is_dir() and not entry.name.startswith(".") and (entry / "profile.yaml").exists()
    )

def format_validation_errors(exc: ValidationError) -> list[str]:
    formatted: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ()))
        msg = err.get("msg", "invalide value")
        if err.get("type") == "missing":
            msg = "missing required field"
        elif err.get("type") == "string_too_short":
            msg = "field cannot be empty"
        formatted.append(f"{loc}: {msg}" if loc else msg)
    return formatted

def _looks_like_font_path(value: str) -> bool:
    lower = value.lower()
    return "/" in value or lower.endswith(_FONT_EXTENSIONS)

def _check_assets(brand_dir: Path, profile: BrandProfile) -> tuple[dict[str, bool], list[str]]:
    checks: dict[str, str] = {
        "brand.logo" : profile.brand.logo,
        "product.brochure": profile.product.brochure,
    }

    if _looks_like_font_path(profile.brand.fonts.heading):
        checks["brand.fonts.heading"] = profile.brand.fonts.heading
    if _looks_like_font_path(profile.brand.fonts.body):
        checks["brand.fonts.body"] = profile.brand.fonts.body

    asset_status: dict[str, bool] = {}
    errors: list[str] = []
    for field_name, rel_path in checks.items():
        exists = (brand_dir / rel_path).is_file()
        asset_status[field_name] = exists
        if not exists:
            errors.append(f"{field_name}: asset file not found ({rel_path})")
    return asset_status, errors

def load_brand_profile(
        brand_id: str,
        *,
        profile_filename: str = "profile.yaml",
        brands_dir: Path | None = None,
        check_assets: bool = True,
        use_cache: bool = True,

) -> ProfileValidationResult:

    base = brands_dir or get_settings().brands_dir
    brand_dir = base / brand_id
    profile_path = brand_dir / profile_filename

    if not profile_path:
        return ProfileValidationResult(
            ok=False,
            brand_id=brand_id,
            errors=[f"Profile file not found: {profile_path}"]
        )
    mtime = profile_path.stat().st_mtime
    cache_key = (str(profile_path.resolve()), brand_id)
    if use_cache and check_assets and cache_key in _PROFILE_CACHE:
        cached_mtime, cached_profile, cached_assets = _PROFILE_CACHE[cache_key]
        if cached_mtime == mtime:
            return ProfileValidationResult(
                ok=True,
                brand_id=brand_id,
                profile=cached_profile,
                asset_status=cached_assets,
            )
        
        

    
    





    