"""Bounded inputs for the catalog polygon viewer."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from spatcat_mcp.models import LayerId

Coordinate = Annotated[float, Field(strict=True, allow_inf_nan=False)]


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
