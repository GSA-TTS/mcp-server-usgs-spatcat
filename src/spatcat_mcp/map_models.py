"""Bounded inputs for the catalog polygon viewer."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from spatcat_mcp.models import Geometry, LayerId

Coordinate = Annotated[float, Field(strict=True, allow_inf_nan=False)]


class MapQueryGeometry(Geometry):
    """Exact catalog selection geometry, also rendered as a query overlay."""

    max_rings = 500


class NLDISelection(BaseModel):
    """Bounded upstream overlays starting at a registered USGS streamgage."""

    model_config = ConfigDict(extra="forbid")
    site_id: Annotated[str, Field(pattern=r"^USGS-[0-9]{8,15}$")]
    distance_km: Coordinate = Field(default=50, gt=0, le=100)
    overlays: list[Literal["basin", "upstream_flowlines", "streamgages"]] = Field(
        default_factory=lambda: ["basin", "upstream_flowlines", "streamgages"],
        min_length=1,
        max_length=3,
    )

    @model_validator(mode="after")
    def unique_overlays(self):
        if len(set(self.overlays)) != len(self.overlays):
            raise ValueError("NLDI overlays must be unique.")
        return self


class MapROI(BaseModel):
    """Non-crossing rectangular WGS84 bounds (longitude, latitude)."""

    model_config = ConfigDict(extra="forbid")
    west: Coordinate = Field(ge=-180, le=180)
    south: Coordinate = Field(ge=-90, le=90)
    east: Coordinate = Field(ge=-180, le=180)
    north: Coordinate = Field(ge=-90, le=90)

    @model_validator(mode="after")
    def ordered(self):
        if self.west >= self.east or self.south >= self.north:
            raise ValueError("Use west < east and south < north; no crossing.")
        return self

    def polygon(self) -> dict:
        return {
            "type": "Polygon",
            "coordinates": [
                [
                    [self.west, self.south],
                    [self.east, self.south],
                    [self.east, self.north],
                    [self.west, self.north],
                    [self.west, self.south],
                ]
            ],
        }


class MapSublayers(BaseModel):
    """An optional explicit polygon sublayer selection for one requested layer."""

    model_config = ConfigDict(extra="forbid")
    layer_id: LayerId
    sublayers: Annotated[
        list[Annotated[int, Field(strict=True, ge=0)]],
        Field(min_length=1, max_length=5),
    ]

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.sublayers)) != len(self.sublayers):
            raise ValueError("Sublayer IDs must be unique.")
        return self
