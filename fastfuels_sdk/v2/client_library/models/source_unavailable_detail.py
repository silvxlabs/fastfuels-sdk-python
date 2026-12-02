from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.outside_source import OutsideSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="SourceUnavailableDetail")


@_attrs_define
class SourceUnavailableDetail:
    """Structured ``detail`` for a 503: an outside data source failed.

    The API created nothing, so the client can send the same request again.

        Attributes:
            source (OutsideSource): Outside data services the API reads while it handles a request.
            message (str): Human-readable explanation and next steps.
            code (str | Unset): Machine-readable error code. Default: 'SOURCE_UNAVAILABLE'.
    """

    source: OutsideSource
    message: str
    code: str | Unset = "SOURCE_UNAVAILABLE"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        message = self.message

        code = self.code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "message": message,
            }
        )
        if code is not UNSET:
            field_dict["code"] = code

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        source = OutsideSource(d.pop("source"))

        message = d.pop("message")

        code = d.pop("code", UNSET)

        source_unavailable_detail = cls(
            source=source,
            message=message,
            code=code,
        )

        source_unavailable_detail.additional_properties = d
        return source_unavailable_detail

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
