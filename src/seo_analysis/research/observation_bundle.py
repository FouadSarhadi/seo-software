"""Versioned local handoff for dated search observations."""
from datetime import datetime
from hashlib import sha256
import json
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from seo_analysis.analysis.fa_text import NORMALIZER_VERSION, normalize

BUNDLE_FILE = "observation-bundle.json"
BUNDLE_TOOL = "research.import-observations"
Text = Annotated[str, Field(min_length=1, max_length=512)]
Key = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")]
Market = Annotated[str, Field(pattern=r"^(?:[A-Z]{2}|WORLDWIDE)$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Result(Record):
    id: Key
    kind: Literal["organic", "feature", "paid"]
    rank: int = Field(strict=True, ge=1, le=1000)
    url: Annotated[str, Field(max_length=4096)]
    title: str = Field(default="", max_length=512)
    evidence: Text | None = None

    @field_validator("url")
    @classmethod
    def public_shape(cls, value):
        parts = urlsplit(value)
        if (parts.scheme not in {"https", "http"} or not parts.hostname or parts.username
                or parts.password is not None or any(c.isspace() or ord(c) < 32 for c in value)):
            raise ValueError("Use an HTTP or HTTPS URL without credentials or whitespace.")
        return value


class Capture(Record):
    id: Key
    query: Text
    engine: Text
    language: Text | None = None
    device: Literal["desktop", "mobile", "tablet", "unknown"]
    requested_market: Market
    effective_market: Market | None
    observed_at: datetime
    status: Literal["complete", "partial", "failed", "unsupported"]
    depth: int = Field(strict=True, ge=0, le=1000)
    reason: Text | None = None
    results: list[Result] = Field(max_length=1000)

    @field_validator("observed_at")
    @classmethod
    def zoned_time(cls, value):
        if value.utcoffset() is None:
            raise ValueError("Include the observation time zone.")
        return value

    @model_validator(mode="after")
    def coherent_coverage(self):
        ids = {row.id for row in self.results}
        slots = {(row.kind, row.rank) for row in self.results}
        if len(ids) != len(self.results) or len(slots) != len(self.results):
            raise ValueError("Result IDs and result-type slots must be unique within a capture.")
        if self.status in {"failed", "unsupported"} and (self.results or self.depth):
            raise ValueError("A failed or unsupported capture cannot report measured results or depth.")
        if self.status == "complete" and not self.depth:
            raise ValueError("A completed capture needs a positive measured depth.")
        if self.status != "complete" and not self.reason:
            raise ValueError("Include a reason for incomplete coverage.")
        if any(row.kind == "organic" and row.rank > self.depth for row in self.results):
            raise ValueError("An organic rank exceeds the recorded depth.")
        return self

    @property
    def query_key(self):
        return normalize(self.query)


def payload_digest(captures):
    """Hash canonical JSON captures with defaults and normalized timestamps."""
    content = json.dumps([item.model_dump(mode="json") for item in captures],
                         sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(content.encode()).hexdigest()


class ObservationBundle(Record):
    schema_version: Literal[1]
    kind: Literal["serp"]
    collector: Text
    collector_version: Text
    source_run_id: Key
    target: Text
    captures_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    captures: list[Capture] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_payload(self):
        if len({item.id for item in self.captures}) != len(self.captures):
            raise ValueError("Capture IDs must be unique within a source run.")
        if payload_digest(self.captures) != self.captures_sha256:
            raise ValueError("Capture checksum does not match the manifest.")
        return self

    @property
    def normalizer(self):
        return NORMALIZER_VERSION
