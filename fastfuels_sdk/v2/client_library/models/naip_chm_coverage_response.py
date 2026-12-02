from __future__ import annotations

from collections.abc import Mapping
from typing import (
    TYPE_CHECKING,
    Any,
    Literal,
    Self,
    TypeVar,
    cast,
)

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.naip_chm_year_coverage_response import NaipChmYearCoverageResponse


T = TypeVar("T", bound="NaipChmCoverageResponse")


@_attrs_define
class NaipChmCoverageResponse:
    """Response model for the NAIP CHM coverage pre-flight check.

    Attributes:
        default (int | None): Year a create request without `year` uses: the latest year that fully covers the domain.
            Null when no single year does; such a request then uses the latest year available in each part of the domain.
        years (list[NaipChmYearCoverageResponse]): Every NAIP year in the dataset, newest first.
        product (Literal['naip'] | Unset):  Default: 'naip'.
    """

    default: int | None
    years: list[NaipChmYearCoverageResponse]
    product: Literal["naip"] | Unset = "naip"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        default: int | None
        default = self.default

        years = []
        for years_item_data in self.years:
            years_item = years_item_data.to_dict()
            years.append(years_item)

        product = self.product

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "default": default,
                "years": years,
            }
        )
        if product is not UNSET:
            field_dict["product"] = product

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.naip_chm_year_coverage_response import NaipChmYearCoverageResponse

        d = dict(src_dict)

        def _parse_default(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        default = _parse_default(d.pop("default"))

        years = []
        _years = d.pop("years")
        for years_item_data in _years:
            years_item = NaipChmYearCoverageResponse.from_dict(years_item_data)

            years.append(years_item)

        product = cast(Literal["naip"] | Unset, d.pop("product", UNSET))
        if product != "naip" and not isinstance(product, Unset):
            raise ValueError(f"product must match const 'naip', got '{product}'")

        naip_chm_coverage_response = cls(
            default=default,
            years=years,
            product=product,
        )

        naip_chm_coverage_response.additional_properties = d
        return naip_chm_coverage_response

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
