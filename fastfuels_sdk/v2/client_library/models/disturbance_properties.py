from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DisturbanceProperties")


@_attrs_define
class DisturbanceProperties:
    """Per-feature properties: the FDist code of one disturbance polygon, and
    optional labels describing it.

    The labels are stored as given and are never checked against the code;
    only ``fdist`` drives the fuel model update. Other properties are stored as
    columns, as for any GeoJSON upload.

        Attributes:
            fdist (int): LANDFIRE FDist code, 100 * D_TYPE + 10 * D_SEVERITY + D_TIME. The endpoint description explains in
                further detail.
            name (None | str | Unset): Name of the disturbance, e.g. a fire name.
            type_ (None | str | Unset): Kind of disturbance, e.g. wildfire.
            year (int | None | Unset): Year the disturbance happened.
            severity (None | str | Unset): Severity of the disturbance, e.g. high.
    """

    fdist: int
    name: None | str | Unset = UNSET
    type_: None | str | Unset = UNSET
    year: int | None | Unset = UNSET
    severity: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fdist = self.fdist

        name: None | str | Unset
        if isinstance(self.name, Unset):
            name = UNSET
        else:
            name = self.name

        type_: None | str | Unset
        if isinstance(self.type_, Unset):
            type_ = UNSET
        else:
            type_ = self.type_

        year: int | None | Unset
        if isinstance(self.year, Unset):
            year = UNSET
        else:
            year = self.year

        severity: None | str | Unset
        if isinstance(self.severity, Unset):
            severity = UNSET
        else:
            severity = self.severity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fdist": fdist,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if year is not UNSET:
            field_dict["year"] = year
        if severity is not UNSET:
            field_dict["severity"] = severity

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        fdist = d.pop("fdist")

        def _parse_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        name = _parse_name(d.pop("name", UNSET))

        def _parse_type_(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        type_ = _parse_type_(d.pop("type", UNSET))

        def _parse_year(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        year = _parse_year(d.pop("year", UNSET))

        def _parse_severity(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        severity = _parse_severity(d.pop("severity", UNSET))

        disturbance_properties = cls(
            fdist=fdist,
            name=name,
            type_=type_,
            year=year,
            severity=severity,
        )

        disturbance_properties.additional_properties = d
        return disturbance_properties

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
