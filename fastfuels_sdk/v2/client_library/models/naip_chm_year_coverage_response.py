from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.naip_chm_coverage import NaipChmCoverage

if TYPE_CHECKING:
    from ..models.naip_chm_year_links import NaipChmYearLinks


T = TypeVar("T", bound="NaipChmYearCoverageResponse")


@_attrs_define
class NaipChmYearCoverageResponse:
    """One NAIP year and its coverage of the domain.

    Attributes:
        year (int): NAIP acquisition year.
        coverage (NaipChmCoverage): How much of a domain a NAIP year covers.
        percent (float): Share of the domain this year covers, in percent.
        links (NaipChmYearLinks): Actions available for a NAIP year on this domain.
    """

    year: int
    coverage: NaipChmCoverage
    percent: float
    links: NaipChmYearLinks
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        year = self.year

        coverage = self.coverage.value

        percent = self.percent

        links = self.links.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "year": year,
                "coverage": coverage,
                "percent": percent,
                "links": links,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.naip_chm_year_links import NaipChmYearLinks

        d = dict(src_dict)
        year = d.pop("year")

        coverage = NaipChmCoverage(d.pop("coverage"))

        percent = d.pop("percent")

        links = NaipChmYearLinks.from_dict(d.pop("links"))

        naip_chm_year_coverage_response = cls(
            year=year,
            coverage=coverage,
            percent=percent,
            links=links,
        )

        naip_chm_year_coverage_response.additional_properties = d
        return naip_chm_year_coverage_response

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
