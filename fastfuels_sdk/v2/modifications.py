"""
fastfuels_sdk/v2/modifications.py

Modification primitives for grids and tree inventories.

A modification is a rule applied to a resource: it pairs *conditions* (spatial
or value tests, all ANDed) with *actions* applied to whatever the conditions
select. ``mask`` builds a grid modification; ``tree_attribute`` /
``tree_within`` / ``remove_trees`` / ``modify_trees`` build inventory
modifications so callers don't hand-assemble the generated models.
"""

from typing import List, Optional, Union

from fastfuels_sdk.v2.client_library.models import (
    GridFeatureSpatialCondition,
    GridModification,
    GridModificationAction,
    GridSpatialTarget,
    InventoryAttribute,
    InventoryFeatureSpatialCondition,
    InventoryModification,
    InventoryModificationAction,
    InventoryModificationCondition,
    Modifier,
    Operator,
    RemoveAction,
    SpatialOperator,
)
from fastfuels_sdk.v2.client_library.types import UNSET

__all__ = [
    "mask",
    "tree_attribute",
    "tree_within",
    "remove_trees",
    "modify_trees",
]

# Comparison operators accept both their enum names and the symbolic forms.
_OPERATORS = {
    "<": Operator.LT,
    "lt": Operator.LT,
    "<=": Operator.LE,
    "le": Operator.LE,
    ">": Operator.GT,
    "gt": Operator.GT,
    ">=": Operator.GE,
    "ge": Operator.GE,
    "==": Operator.EQ,
    "eq": Operator.EQ,
    "!=": Operator.NE,
    "ne": Operator.NE,
}


def _feature_id(feature) -> str:
    """Accept a ``Feature`` record or a bare id string."""
    return getattr(feature, "id", feature)


def _operator(operator) -> Operator:
    """Coerce a symbolic ("<") or named ("lt") operator, or enum member."""
    if isinstance(operator, Operator):
        return operator
    try:
        return _OPERATORS[operator]
    except (KeyError, TypeError):
        raise ValueError(
            f"Unknown operator {operator!r}. Use one of "
            f"{sorted(_OPERATORS)} or an Operator member."
        )


def mask(
    feature,
    band: Union[str, List[str]],
    value: Union[float, int, str] = 0.0,
    *,
    operator: str = "within",
    buffer_m: Optional[float] = None,
    target: Optional[str] = None,
) -> GridModification:
    """Build a modification that overwrites a band where cells fall within a feature.

    Pass a completed feature (road, water, building, or layerset) in the same
    domain as the grid, and every grid cell selected by the spatial
    ``operator`` has ``band`` replaced with ``value``. The returned
    modification is suitable for the ``modifications=`` argument of any grid
    creator.

    Parameters
    ----------
    feature : Feature or str
        The feature to mask against, or its id. Must be ``completed`` and
        belong to the same domain as the grid being modified.
    band : str or list of str
        The band(s) to overwrite, using dot-notation keys (e.g. ``"fbfm"``,
        ``"fuel_load.1hr"``). A list applies the same value to every band.
    value : float, int, or str, default 0.0
        The replacement value written to ``band`` for matching cells.
    operator : {"within", "intersects", "outside"}, default "within"
        Which cells to select relative to the feature geometry.
    buffer_m : float, optional
        Buffer applied to the feature geometry, in meters in the domain's
        projected CRS, before testing (e.g. to widen a road corridor).
        Defaults to no buffer.
    target : {"centroid", "cell"}, optional
        Which part of each grid cell is tested against the geometry. Defaults
        to the API default (``"centroid"``). Use ``"cell"`` with
        ``operator="intersects"`` to select every cell a geometry touches;
        with ``operator="within"``, ``"cell"`` selects only cells lying
        entirely inside the geometry.

    Returns
    -------
    GridModification
        A modification to pass in a creator's ``modifications=`` list.

    Examples
    --------
    Mask roads, widened by 5 m, to a non-burnable fuel model code:

    >>> import fastfuels_sdk.v2 as ff
    >>> roads = ff.features.create_road_feature_from_osm(domain)
    >>> roads.wait()
    >>> grid = ff.grids.create_fuel_model_grid_from_landfire_fbfm40(
    ...     domain,
    ...     output_resolution_m=30,
    ...     modifications=[ff.mask(roads, "fbfm", 91, buffer_m=5)],
    ... )
    """
    bands = [band] if isinstance(band, str) else list(band)
    condition = GridFeatureSpatialCondition(
        source="feature",
        operator=SpatialOperator(operator),
        feature_id=_feature_id(feature),
        buffer_m=buffer_m if buffer_m is not None else UNSET,
        target=GridSpatialTarget(target) if target is not None else UNSET,
    )
    actions = [
        GridModificationAction(band=b, modifier=Modifier.REPLACE, value=value)
        for b in bands
    ]
    return GridModification(conditions=[condition], actions=actions)


# ---------------------------------------------------------------------------
# Tree-inventory modifications
# ---------------------------------------------------------------------------
#
# An inventory modification pairs conditions (ANDed) with actions applied to
# the matching trees. ``tree_attribute`` / ``tree_within`` build conditions;
# ``remove_trees`` / ``modify_trees`` assemble the modification. Pass the result
# to a tree-inventory creator's ``modifications=`` argument or to
# ``Inventory.apply_modifications``.


def tree_attribute(attribute, operator, value, *, unit: Optional[str] = None):
    """Build a condition testing a per-tree attribute.

    A tree with no value for the attribute never matches, even with ``"!="``.

    Parameters
    ----------
    attribute : str
        The tree attribute to test: "dbh" (cm), "height" (m),
        "crown_base_height" (m), "fia_species_code", or "tree_id" (an
        ``InventoryAttribute`` member is also accepted).
    operator : str
        A comparison: ``"<"``, ``"<="``, ``">"``, ``">="``, ``"=="``, ``"!="``
        (or the names ``"lt"``, ``"le"``, ``"gt"``, ``"ge"``, ``"eq"``,
        ``"ne"``; an ``Operator`` member is also accepted).
        "fia_species_code" and "tree_id" accept only ``"=="`` and ``"!="``.
    value : float, int, or list
        The number to compare against. ``"=="`` and ``"!="`` also accept a
        list of numbers: ``"=="`` matches any of them, ``"!="`` none of them.
    unit : str, optional
        Unit of ``value`` if not the attribute's default.

    Returns
    -------
    InventoryModificationCondition
        A condition for ``remove_trees`` / ``modify_trees``.
    """
    return InventoryModificationCondition(
        attribute=_tree_attribute(attribute),
        operator=_operator(operator),
        value=value,
        unit=unit if unit is not None else UNSET,
    )


def tree_within(feature, *, buffer_m: Optional[float] = None, operator: str = "within"):
    """Build a condition selecting trees by their location relative to a feature.

    Parameters
    ----------
    feature : Feature or str
        The feature to test against, or its id. Must be ``completed`` and in
        the same domain as the inventory.
    buffer_m : float, optional
        Buffer applied to the feature geometry, in meters in the domain's
        projected CRS, before testing.
    operator : {"within", "intersects", "outside"}, default "within"
        Which trees to select relative to the feature geometry.

    Returns
    -------
    InventoryFeatureSpatialCondition
        A condition for ``remove_trees`` / ``modify_trees``.
    """
    return InventoryFeatureSpatialCondition(
        source="feature",
        operator=SpatialOperator(operator),
        feature_id=_feature_id(feature),
        buffer_m=buffer_m if buffer_m is not None else UNSET,
    )


def remove_trees(*conditions) -> InventoryModification:
    """Build a modification that removes the trees matching every condition.

    Parameters
    ----------
    *conditions
        One or more conditions from :func:`tree_attribute` / :func:`tree_within`
        (ANDed). At least one is required.

    Returns
    -------
    InventoryModification
        For a creator's ``modifications=`` list or
        :meth:`Inventory.apply_modifications`.

    Examples
    --------
    >>> import fastfuels_sdk.v2 as ff
    >>> inventory.apply_modifications([ff.remove_trees(ff.tree_attribute("dbh", "<", 10))])
    """
    if not conditions:
        raise ValueError("remove_trees requires at least one condition.")
    return InventoryModification(conditions=list(conditions), actions=[RemoveAction()])


def modify_trees(
    attribute, modifier, value, *conditions, unit: Optional[str] = None
) -> InventoryModification:
    """Build a modification that changes an attribute on the matching trees.

    Parameters
    ----------
    attribute : str
        The attribute to change ("dbh" (cm), "height" (m),
        "crown_base_height" (m), "fia_species_code"; an ``InventoryAttribute``
        member is also accepted).
    modifier : str
        How to change it: "replace", "add", "subtract", "multiply", or
        "divide" (a ``Modifier`` member is also accepted).
        "fia_species_code" accepts only "replace". To drop trees, use
        :func:`remove_trees` instead.
    value : float or int
        The operand for ``modifier``. Must be a whole number for
        "fia_species_code".
    *conditions
        One or more conditions from :func:`tree_attribute` / :func:`tree_within`
        (ANDed). At least one is required.
    unit : str, optional
        Unit of ``value`` if not the attribute's default.

    Returns
    -------
    InventoryModification
        For a creator's ``modifications=`` list or
        :meth:`Inventory.apply_modifications`.

    Examples
    --------
    >>> import fastfuels_sdk.v2 as ff
    >>> inventory.apply_modifications([
    ...     ff.modify_trees("height", "multiply", 0.9, ff.tree_attribute("dbh", ">", 0))
    ... ])
    """
    if not conditions:
        raise ValueError("modify_trees requires at least one condition.")
    action = InventoryModificationAction(
        attribute=_tree_attribute(attribute),
        modifier=Modifier(modifier),
        value=value,
        unit=unit if unit is not None else UNSET,
    )
    return InventoryModification(conditions=list(conditions), actions=[action])


def _tree_attribute(attribute) -> InventoryAttribute:
    """Coerce a string or enum member to an ``InventoryAttribute``."""
    if isinstance(attribute, InventoryAttribute):
        return attribute
    return InventoryAttribute(attribute)


# ---------------------------------------------------------------------------
# Feature masks
# ---------------------------------------------------------------------------
#
# ``feature_masks=`` on the grid and tree-inventory creators (and the
# ``apply_feature_masks`` methods) expands a list of features into the
# modification rules above, so callers don't need to know each grid's band
# keys or what value a non-burnable cell carries.
#
# Grid bands are set to what the API itself produces for non-burnable ground:
# fuel-model codes become the LANDFIRE non-burnable code (NB8 open water for
# water features, NB1 urban/developed for everything else), FCCS fuelbeds
# become bare ground (0), and fuel quantities and canopy structure become 0 —
# the values the FBFM/FCCS lookups return for non-burnable codes. Bands with
# no "no fuel" value (moisture, curing, topography) are left alone.
#
# The API ANDs conditions within a rule, so a union of features needs one rule
# per feature.

_NB1_URBAN = 91
_NB8_WATER = 98
_FUEL_MODEL_BANDS = frozenset({"fbfm", "fbfm13"})
_ZERO_BANDS = frozenset({"fccs", "fuel_depth", "duff_depth", "cbd", "cbh", "cc", "chm"})
_ZERO_BAND_PREFIXES = ("fuel_load.", "savr.")


def _masked_value(band: str, feature_type: Optional[str]):
    """The value ``band`` takes under a feature mask, or None to leave it."""
    if band in _FUEL_MODEL_BANDS:
        return _NB8_WATER if feature_type == "water" else _NB1_URBAN
    if band in _ZERO_BANDS or band.startswith(_ZERO_BAND_PREFIXES):
        return 0
    return None


def _feature_list(feature_masks) -> list:
    """Accept one feature (or id) or a list/tuple of them."""
    if isinstance(feature_masks, (list, tuple)):
        return list(feature_masks)
    return [feature_masks]


def _feature_type(feature, domain_id: str) -> str:
    """A feature's type string, fetching the feature when given a bare id."""
    if isinstance(feature, str):
        # Imported here: features is a sibling resource module, and only bare
        # ids on fuel-model grids need the round trip.
        from fastfuels_sdk.v2.features import get_feature

        feature = get_feature(domain_id, feature)
    return getattr(feature.type_, "value", feature.type_)


def _grid_feature_masks(feature_masks, bands, domain_id: str) -> List[GridModification]:
    """Expand ``feature_masks`` into one non-burnable rule per feature.

    ``bands`` are the keys (or enum members) of the bands the grid carries.
    Raises ``ValueError`` when none of them has a non-burnable value.
    """
    features = _feature_list(feature_masks)
    if not features:
        return []
    keys = [getattr(band, "value", band) for band in bands]
    maskable = [key for key in keys if _masked_value(key, None) is not None]
    if not maskable:
        raise ValueError(
            f"feature_masks can't be applied to bands {keys}: none of them holds "
            "fuel. Build rules with ff.mask(feature, band, value) instead."
        )
    needs_type = bool(_FUEL_MODEL_BANDS.intersection(maskable))
    rules = []
    for feature in features:
        feature_type = _feature_type(feature, domain_id) if needs_type else None
        condition = GridFeatureSpatialCondition(
            source="feature",
            operator=SpatialOperator.WITHIN,
            feature_id=_feature_id(feature),
        )
        actions = [
            GridModificationAction(
                band=key,
                modifier=Modifier.REPLACE,
                value=_masked_value(key, feature_type),
            )
            for key in maskable
        ]
        rules.append(GridModification(conditions=[condition], actions=actions))
    return rules


def _inventory_feature_masks(feature_masks) -> List[InventoryModification]:
    """Expand ``feature_masks`` into one remove-trees rule per feature."""
    return [remove_trees(tree_within(f)) for f in _feature_list(feature_masks)]
