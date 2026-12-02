from enum import Enum


class OutsideSource(str, Enum):
    LFPS = "lfps"
    USGS_3DEP_LIDAR_INDEX = "usgs_3dep_lidar_index"
    USGS_3DEP_S3 = "usgs_3dep_s3"
    USGS_LIDAR_CATALOG = "usgs_lidar_catalog"
    USGS_TNM = "usgs_tnm"

    @classmethod
    def _missing_(cls, value: object) -> "OutsideSource | None":
        """Parse a value this SDK version doesn't know as an ``UNKNOWN`` member
        that keeps the value, so new API values don't break older SDKs."""
        if not isinstance(value, str):
            return None
        member = str.__new__(cls, value)
        member._name_ = "UNKNOWN"
        member._value_ = value
        return member

    def __str__(self) -> str:
        return str(self.value)
