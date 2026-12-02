from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.naip_chm_create_link import NaipChmCreateLink


T = TypeVar("T", bound="NaipChmYearLinks")


@_attrs_define
class NaipChmYearLinks:
    """Actions available for a NAIP year on this domain.

    Attributes:
        create (NaipChmCreateLink | None): Request that creates a grid from this year. Null when the year doesn't cover
            the domain, so the create would be rejected.
    """

    create: NaipChmCreateLink | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.naip_chm_create_link import NaipChmCreateLink

        create: dict[str, Any] | None
        if isinstance(self.create, NaipChmCreateLink):
            create = self.create.to_dict()
        else:
            create = self.create

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "create": create,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.naip_chm_create_link import NaipChmCreateLink

        d = dict(src_dict)

        def _parse_create(data: object) -> NaipChmCreateLink | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                create_type_0 = NaipChmCreateLink.from_dict(data)

                return create_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(NaipChmCreateLink | None, data)

        create = _parse_create(d.pop("create"))

        naip_chm_year_links = cls(
            create=create,
        )

        naip_chm_year_links.additional_properties = d
        return naip_chm_year_links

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
