from __future__ import annotations

from collections.abc import Mapping
from typing import (
    Any,
    Literal,
    Self,
    TypeVar,
    cast,
)

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="QUICFireExportAlignmentGridTarget")


@_attrs_define
class QUICFireExportAlignmentGridTarget:
    """Anchor the fire grid to an existing grid's lattice.

    Useful when role grids share a non-Domain-anchored lattice (e.g. all
    chained off a `target="native"` master grid). The referenced grid's
    CRS, transform, and shape become the fire grid's horizontal lattice.
    The layer count is taken from the canopy grid (1 with no canopy).

        Attributes:
            target (Literal['grid']):
            grid_id (str): Existing grid whose horizontal lattice (CRS, transform, shape) the fire grid should match
                exactly.
            dz (float | None | Unset): Vertical fire-grid cell size, in meters. If omitted, the 3D tree grid's
                `resolution.vertical` is used, or 1 m for a surface-only export. When set with canopy roles, it must equal the
                tree grid's `resolution.vertical`, or the request is rejected with 422.
    """

    target: Literal["grid"]
    grid_id: str
    dz: float | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target = self.target

        grid_id = self.grid_id

        dz: float | None | Unset
        if isinstance(self.dz, Unset):
            dz = UNSET
        else:
            dz = self.dz

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target": target,
                "grid_id": grid_id,
            }
        )
        if dz is not UNSET:
            field_dict["dz"] = dz

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        target = cast(Literal["grid"], d.pop("target"))
        if target != "grid":
            raise ValueError(f"target must match const 'grid', got '{target}'")

        grid_id = d.pop("grid_id")

        def _parse_dz(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        dz = _parse_dz(d.pop("dz", UNSET))

        quic_fire_export_alignment_grid_target = cls(
            target=target,
            grid_id=grid_id,
            dz=dz,
        )

        quic_fire_export_alignment_grid_target.additional_properties = d
        return quic_fire_export_alignment_grid_target

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
