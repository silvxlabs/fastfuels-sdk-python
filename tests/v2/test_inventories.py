"""
tests/v2/test_inventories.py
"""

# Core imports
import io
import json
import zipfile
from http import HTTPStatus
from types import SimpleNamespace
from uuid import uuid4

# Internal imports
from fastfuels_sdk.v2 import inventories
from fastfuels_sdk.v2._jobs import JobFailedError
from fastfuels_sdk.v2.grids import Grid
from fastfuels_sdk.v2.features import Feature
from fastfuels_sdk.v2.inventories import (
    ChmInventoryCrownSegmentation,
    CrownFeatureCrownGeometrySource,
    Inventory,
    ParametricCrownGeometrySource,
    ReimputationMethod,
    _build_crown_base_height_model,
    _build_fusion_method,
    create_tree_inventory_from_chm_grid,
    create_tree_inventory_with_crown_base_height_allometry,
    create_tree_inventory_from_file,
    create_tree_inventory_with_gdam_allometry,
    create_tree_inventory_from_pim_chm_fusion,
    create_tree_inventory_from_pim_grid,
    get_inventory,
    list_inventories,
)
from fastfuels_sdk.v2.treatments import (
    basal_area_treatment,
    crown_spacing_treatment,
    diameter_treatment,
)
from fastfuels_sdk.v2.modifications import remove_trees, tree_attribute
from fastfuels_sdk.v2.client_library.models import (
    CategoricalColumnSummary,
    Column,
    ColumnType,
    ContinuousColumnSummary,
    Export as ExportModel,
    ExportSource,
    FIASpeciesGroupShare,
    FiaNationalLogit2026Model,
    GdamModel,
    Inventory as InventoryModel,
    InventoryAttribute,
    InventoryCrownSpacingTreatment,
    InventoryDataResponse,
    InventoryExportFormat,
    InventoryJsonOrientation,
    InventoryModification,
    InventoryModificationAction,
    InventoryModificationCondition,
    InventorySource,
    InventoryType,
    JobError,
    JobStatus,
    Modifier,
    Monleon2004Eq1Model,
    Monleon2004Eq2Model,
    Randolph2010Model,
    StemIsolationVwf,
    Operator,
    ToneyReeves2009Model,
    TreeForestryMetrics,
    Westfall2019Model,
)
from fastfuels_sdk.v2.client_library.types import UNSET, Response
from fastfuels_sdk.v2.exceptions import (
    NotFoundException,
    UnprocessableEntityException,
)

# External imports
import numpy as np
import pandas as pd
import pyarrow as pa
import pytest
import requests

from tests.v2.utils import real_dispatch_client

# The test_domain and completed_* fixtures are session-scoped and shared
# across modules (tests/v2/conftest.py). They are READ-ONLY: tests that
# mutate or delete create throwaways (duplicates). Creates skip worker
# dispatch unless the test requests real_dispatch (see conftest.py).


@pytest.fixture(scope="class")
def throwaway_inventory(completed_tree_inventory):
    """A mutable, pending copy of the shared inventory."""
    inventory = completed_tree_inventory.duplicate(name="throwaway_copy")
    yield inventory
    inventory.delete()


@pytest.fixture(scope="module")
def completed_throwaway_inventory(completed_tree_inventory):
    """A completed, mutable copy of the shared inventory. The apply tests
    re-derive it in place in turn; each checks only its own ledger.
    """
    with real_dispatch_client():
        inventory = completed_tree_inventory.duplicate(name="throwaway_copy")
        inventory.wait()
    yield inventory
    inventory.delete()


class TestCreateTreeInventoryFromPimGrid:
    def test_create(self, test_domain, completed_pim_grid):
        inventory = create_tree_inventory_from_pim_grid(
            test_domain,
            completed_pim_grid,
            seed=42,
            name="throwaway_pim_inventory",
        )
        assert len(inventory.id) > 0
        assert inventory.domain_id == test_domain.id
        assert inventory.status in (JobStatus.PENDING, JobStatus.RUNNING)
        inventory.delete()

    def test_accepts_grid_id_string(self, test_domain, completed_pim_grid):
        inventory = create_tree_inventory_from_pim_grid(
            test_domain, completed_pim_grid.id, seed=42
        )
        assert inventory.domain_id == test_domain.id
        inventory.delete()

    def test_completed_fixture(self, completed_tree_inventory):
        assert completed_tree_inventory.status == JobStatus.COMPLETED
        assert completed_tree_inventory.georeference is not None
        assert completed_tree_inventory.checksum


class TestCreateTreeInventoryFromPimChmFusion:
    # The shared 1 m CHM is finer than the default 7.5 m reimputation
    # resolution, which must lie between the CHM and PIM cell sizes

    def test_create(self, test_domain, completed_pim_grid, completed_fine_chm_grid):
        inventory = create_tree_inventory_from_pim_chm_fusion(
            test_domain,
            completed_pim_grid,
            completed_fine_chm_grid,
            seed=42,
            name="throwaway_fusion_inventory",
        )
        assert len(inventory.id) > 0
        assert inventory.domain_id == test_domain.id
        assert inventory.status in (JobStatus.PENDING, JobStatus.RUNNING)
        assert inventory.source["source_pim_grid_id"] == completed_pim_grid.id
        assert inventory.source["source_chm_grid_id"] == completed_fine_chm_grid.id
        assert inventory.source["fusion"] == ["chm"]
        assert inventory.source["method"]["name"] == "reimputation"
        inventory.delete()

    def test_accepts_grid_id_strings(
        self, test_domain, completed_pim_grid, completed_fine_chm_grid
    ):
        inventory = create_tree_inventory_from_pim_chm_fusion(
            test_domain, completed_pim_grid.id, completed_fine_chm_grid.id, seed=42
        )
        assert inventory.domain_id == test_domain.id
        inventory.delete()

    def test_method_is_recorded_on_source(
        self, test_domain, completed_pim_grid, completed_fine_chm_grid
    ):
        inventory = create_tree_inventory_from_pim_chm_fusion(
            test_domain,
            completed_pim_grid,
            completed_fine_chm_grid,
            method={"resolution": 15, "min_height": 3.0, "cover_threshold": 0.3},
            seed=42,
        )
        assert inventory.source["method"] == {
            "name": "reimputation",
            "resolution": 15,
            "min_height": 3.0,
            "cover_threshold": 0.3,
        }
        inventory.delete()

    def test_resolution_finer_than_chm_is_rejected(
        self, test_domain, completed_pim_grid, completed_fine_chm_grid
    ):
        with pytest.raises(UnprocessableEntityException, match="finer"):
            create_tree_inventory_from_pim_chm_fusion(
                test_domain,
                completed_pim_grid,
                completed_fine_chm_grid,
                method=ReimputationMethod(resolution=0.5),
            )

    def test_completes_with_pim_columns(
        self, real_dispatch, test_domain, completed_pim_grid, completed_fine_chm_grid
    ):
        inventory = create_tree_inventory_from_pim_chm_fusion(
            test_domain, completed_pim_grid, completed_fine_chm_grid, seed=42
        )
        inventory.wait()
        assert inventory.status == JobStatus.COMPLETED
        trees = inventory.to_dataframe()
        assert len(trees) > 0
        assert {"x", "y", "dbh", "height", "crown_ratio", "crown_base_height"} <= set(
            trees.columns
        )
        inventory.delete()


class TestBuildFusionMethod:
    def test_none_is_unset(self):
        assert _build_fusion_method(None) is UNSET

    def test_model_passes_through(self):
        method = ReimputationMethod(cover_threshold=0.5)
        assert _build_fusion_method(method) is method

    def test_mapping_builds_model(self):
        method = _build_fusion_method({"resolution": 10, "cover_threshold": 0.3})
        assert isinstance(method, ReimputationMethod)
        assert method.to_dict() == {
            "name": "reimputation",
            "resolution": 10,
            "min_height": 2.0,
            "cover_threshold": 0.3,
        }

    def test_rejects_other_types(self):
        with pytest.raises(ValueError, match="ReimputationMethod"):
            _build_fusion_method("reimputation")

    def test_request_body(self, monkeypatch):
        captured = {}

        def fake_create(domain_id, *, client, body):
            captured.update(domain_id=domain_id, body=body.to_dict())
            return Response(
                status_code=HTTPStatus.CREATED,
                content=b"",
                headers={},
                parsed=InventoryModel(
                    id="inventory-id",
                    domain_id=domain_id,
                    type_=InventoryType.TREE,
                    status=JobStatus.PENDING,
                    source=InventorySource(),
                ),
            )

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.create_pim_chm_fusion_inventory.sync_detailed",
            fake_create,
        )

        inventory = create_tree_inventory_from_pim_chm_fusion(
            "domain-id", "pim-id", "chm-id", method={"cover_threshold": 0.3}, seed=7
        )

        assert isinstance(inventory, Inventory)
        assert captured["domain_id"] == "domain-id"
        assert captured["body"] == {
            "source_pim_grid_id": "pim-id",
            "source_chm_grid_id": "chm-id",
            "method": {
                "name": "reimputation",
                "resolution": 7.5,
                "min_height": 2.0,
                "cover_threshold": 0.3,
            },
            "seed": 7,
            "name": "",
            "description": "",
        }


class TestForestryMetrics:
    @staticmethod
    def _model(forestry_metrics=UNSET):
        return InventoryModel(
            id="inventory-id",
            domain_id="domain-id",
            type_=InventoryType.TREE,
            status=JobStatus.COMPLETED,
            source=InventorySource(),
            forestry_metrics=forestry_metrics,
        )

    def test_wraps_metrics_record(self):
        metrics = TreeForestryMetrics(
            type_="tree",
            tree_count=120,
            basal_area_per_area=87.5,
            tree_density=240.0,
            quadratic_mean_diameter=9.4,
            dominant_species_groups=[
                FIASpeciesGroupShare(
                    spgrpcd=3,
                    name="Douglas-fir",
                    basal_area_share=0.62,
                )
            ],
        )

        inventory = Inventory._from_model(self._model(metrics))

        assert isinstance(inventory.forestry_metrics, TreeForestryMetrics)
        assert inventory.forestry_metrics.tree_count == 120
        assert inventory.forestry_metrics.dominant_species_groups[0].spgrpcd == 3

    def test_normalizes_missing_metrics_to_none(self):
        inventory = Inventory._from_model(self._model())

        assert inventory.forestry_metrics is None

    def test_completed_inventory_metrics_live(self, completed_tree_inventory):
        metrics = completed_tree_inventory.forestry_metrics

        assert isinstance(metrics, TreeForestryMetrics)
        assert metrics.type_ == "tree"
        assert (
            metrics.tree_count
            == completed_tree_inventory.get_data_metadata().total_rows
        )
        assert metrics.basal_area_per_area > 0
        assert metrics.tree_density > 0
        assert metrics.quadratic_mean_diameter > 0
        assert len(metrics.dominant_species_groups) > 0
        assert [
            group.basal_area_share for group in metrics.dominant_species_groups
        ] == (
            sorted(
                (group.basal_area_share for group in metrics.dominant_species_groups),
                reverse=True,
            )
        )


class TestColumnSummary:
    @staticmethod
    def _inventory_with_column(column):
        return Inventory(
            id="inventory-id",
            domain_id="domain-id",
            type_=InventoryType.TREE,
            status=JobStatus.COMPLETED,
            source=InventorySource(),
            columns=[column],
        )

    def test_returns_continuous_summary(self):
        summary = ContinuousColumnSummary(
            type_="continuous",
            count=10,
            null_count=0,
            min_=1.0,
            max_=5.0,
            mean=3.0,
            std=1.0,
        )
        inventory = self._inventory_with_column(
            Column(key="dbh", type_=ColumnType.CONTINUOUS, summary=summary)
        )

        assert inventory.column_summary("dbh") is summary
        assert inventory.column_summary("dbh").mean == 3.0

    def test_returns_categorical_summary(self):
        summary = CategoricalColumnSummary(
            type_="categorical", count=10, null_count=1, unique_count=3
        )
        inventory = self._inventory_with_column(
            Column(
                key="fia_species_code",
                type_=ColumnType.CATEGORICAL,
                summary=summary,
            )
        )

        assert inventory.column_summary("fia_species_code") is summary
        assert inventory.column_summary("fia_species_code").unique_count == 3

    def test_none_when_not_computed(self):
        inventory = self._inventory_with_column(
            Column(key="dbh", type_=ColumnType.CONTINUOUS)
        )

        assert inventory.column_summary("dbh") is None

    def test_unknown_column_raises(self):
        inventory = self._inventory_with_column(
            Column(key="dbh", type_=ColumnType.CONTINUOUS)
        )

        with pytest.raises(ValueError, match="no column"):
            inventory.column_summary("height")

    def test_summaries_live(self, completed_tree_inventory):
        dbh = completed_tree_inventory.column_summary("dbh")
        species = completed_tree_inventory.column_summary("fia_species_code")
        tree_count = completed_tree_inventory.get_data_metadata().total_rows

        assert isinstance(dbh, ContinuousColumnSummary)
        assert dbh.type_ == "continuous"
        assert dbh.count == tree_count
        assert dbh.null_count == 0
        assert dbh.mean > 0

        assert isinstance(species, CategoricalColumnSummary)
        assert species.type_ == "categorical"
        assert species.count == tree_count
        assert species.null_count == 0
        assert species.unique_count > 0


class TestCreateTreeInventoryFromFile:
    def test_unknown_extension_raises(self, test_domain):
        with pytest.raises(ValueError, match="upload format"):
            create_tree_inventory_from_file(test_domain, "trees.parquet")

    def test_create_from_csv(self, real_dispatch, test_domain, tmp_path):
        # Tree records at the center of the domain, in the domain CRS
        x_center = (test_domain.bbox[0] + test_domain.bbox[2]) / 2
        y_center = (test_domain.bbox[1] + test_domain.bbox[3]) / 2
        trees = pd.DataFrame(
            {
                "x": [x_center, x_center + 10],
                "y": [y_center, y_center + 10],
                "height": [12.0, 8.5],
                "dbh": [25.0, 18.0],
                "crown_ratio": [0.4, 0.5],
                "fia_species_code": [122, 122],
                "fia_status_code": [1, 1],
            }
        )
        path = tmp_path / "trees.csv"
        trees.to_csv(path, index=False)

        inventory = create_tree_inventory_from_file(
            test_domain, str(path), name="throwaway_upload"
        )
        assert len(inventory.id) > 0
        assert inventory.domain_id == test_domain.id
        # Processing the uploaded file runs as a background job
        inventory.wait()
        assert inventory.status == JobStatus.COMPLETED
        assert len(inventory.to_dataframe()) == 2
        inventory.delete()


class TestCreateTreeInventoryWithGdamAllometry:
    def test_create_returns_new_pending_inventory(
        self, test_domain, completed_tree_inventory
    ):
        imputed = create_tree_inventory_with_gdam_allometry(
            test_domain,
            completed_tree_inventory,
            impute_columns=["dbh", "crown_ratio"],
            name="throwaway_gdam",
        )
        assert isinstance(imputed, Inventory)
        assert imputed.id != completed_tree_inventory.id
        assert imputed.domain_id == test_domain.id
        assert imputed.status in (JobStatus.PENDING, JobStatus.RUNNING)
        imputed.delete()

    def test_accepts_inventory_id_string(self, test_domain, completed_tree_inventory):
        imputed = create_tree_inventory_with_gdam_allometry(
            test_domain, completed_tree_inventory.id
        )
        assert imputed.domain_id == test_domain.id
        imputed.delete()


class TestCreateTreeInventoryWithCrownBaseHeightAllometry:
    def test_create_returns_new_pending_inventory(
        self, test_domain, completed_tree_inventory
    ):
        # The PIM fixture already has a crown base height for every tree, so
        # the API requires overwrite=True.
        inventory = create_tree_inventory_with_crown_base_height_allometry(
            test_domain,
            completed_tree_inventory,
            model="toney_reeves_2009",
            overwrite=True,
            name="throwaway_crown_base_height",
        )
        assert isinstance(inventory, Inventory)
        assert inventory.id != completed_tree_inventory.id
        assert inventory.domain_id == test_domain.id
        assert inventory.status in (JobStatus.PENDING, JobStatus.RUNNING)
        inventory.delete()


class TestBuildCrownBaseHeightModel:
    @pytest.mark.parametrize(
        "name, model_cls",
        [
            ("fia_national_logit_2026", FiaNationalLogit2026Model),
            ("monleon_2004_eq1", Monleon2004Eq1Model),
            ("monleon_2004_eq2", Monleon2004Eq2Model),
            ("toney_reeves_2009", ToneyReeves2009Model),
            ("randolph_2010", Randolph2010Model),
            ("westfall_2019", Westfall2019Model),
            ("gdam", GdamModel),
        ],
    )
    def test_name_builds_model(self, name, model_cls):
        model = _build_crown_base_height_model(name, "model")
        assert isinstance(model, model_cls)
        assert model.to_dict() == {"name": name}

    def test_none_is_unset(self):
        assert _build_crown_base_height_model(None, "model") is UNSET

    def test_model_passes_through(self):
        model = GdamModel()
        assert _build_crown_base_height_model(model, "model") is model

    def test_mapping_builds_model(self):
        model = _build_crown_base_height_model({"name": "westfall_2019"}, "model")
        assert isinstance(model, Westfall2019Model)

    @pytest.mark.parametrize(
        "value", ["fia_national", {"method": "gdam"}, 3, ReimputationMethod()]
    )
    def test_rejects_unknown(self, value):
        with pytest.raises(ValueError, match="crown_base_height_model must be"):
            _build_crown_base_height_model(value, "crown_base_height_model")


class TestCreateTreeInventoryWithCrownBaseHeightAllometryRequest:
    @pytest.fixture
    def captured(self, monkeypatch):
        captured = {}

        def fake_create(domain_id, *, client, body):
            captured.update(domain_id=domain_id, body=body.to_dict())
            return _created_inventory_response(domain_id)

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.create_crown_base_height_inventory.sync_detailed",
            fake_create,
        )
        return captured

    def test_defaults(self, captured):
        inventory = create_tree_inventory_with_crown_base_height_allometry(
            "domain-id", "inventory-id"
        )
        assert isinstance(inventory, Inventory)
        assert captured["domain_id"] == "domain-id"
        assert captured["body"] == {
            "source_tree_inventory_id": "inventory-id",
            "overwrite": False,
            "name": "",
            "description": "",
        }

    def test_all_fields(self, captured):
        create_tree_inventory_with_crown_base_height_allometry(
            SimpleNamespace(id="domain-id"),
            SimpleNamespace(id="inventory-id"),
            model="gdam",
            overwrite=True,
            name="cbh",
            description="crown bases",
            tags=["a"],
        )
        assert captured["domain_id"] == "domain-id"
        assert captured["body"] == {
            "source_tree_inventory_id": "inventory-id",
            "model": {"name": "gdam"},
            "overwrite": True,
            "name": "cbh",
            "description": "crown bases",
            "tags": ["a"],
        }

    def test_rejects_unknown_model_before_request(self, captured):
        with pytest.raises(ValueError, match="model must be"):
            create_tree_inventory_with_crown_base_height_allometry(
                "domain-id", "inventory-id", model="cruz_2003"
            )
        assert captured == {}


class TestCreateTreeInventoryWithGdamAllometryRequest:
    @pytest.fixture
    def captured(self, monkeypatch):
        captured = {}

        def fake_create(domain_id, *, client, body):
            captured.update(domain_id=domain_id, body=body.to_dict())
            return _created_inventory_response(domain_id)

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.create_gdam_inventory.sync_detailed",
            fake_create,
        )
        return captured

    def test_defaults(self, captured):
        create_tree_inventory_with_gdam_allometry("domain-id", "inventory-id")
        assert captured["body"] == {
            "source_tree_inventory_id": "inventory-id",
            "overwrite": False,
            "name": "",
            "description": "",
        }

    def test_crown_base_height_model_and_overwrite(self, captured):
        create_tree_inventory_with_gdam_allometry(
            "domain-id",
            "inventory-id",
            impute_columns=["dbh", "crown_base_height"],
            crown_base_height_model="fia_national_logit_2026",
            overwrite=True,
        )
        body = captured["body"]
        assert body["impute_columns"] == ["dbh", "crown_base_height"]
        assert body["crown_base_height_model"] == {"name": "fia_national_logit_2026"}
        assert body["overwrite"] is True

    def test_seed(self, captured):
        create_tree_inventory_with_gdam_allometry("domain-id", "inventory-id", seed=42)
        assert captured["body"]["seed"] == 42


class TestFromId:
    def test_success(self, test_domain, completed_tree_inventory):
        inventory = Inventory.from_id(test_domain.id, completed_tree_inventory.id)
        assert inventory.id == completed_tree_inventory.id
        assert inventory.domain_id == test_domain.id

    def test_not_found(self, test_domain):
        with pytest.raises(NotFoundException):
            Inventory.from_id(test_domain.id, uuid4().hex)


class TestGetInventory:
    def test_get_inventory_returns_new_instance(
        self, test_domain, completed_tree_inventory
    ):
        inventory = get_inventory(test_domain, completed_tree_inventory.id)
        assert inventory.id == completed_tree_inventory.id
        assert inventory is not completed_tree_inventory


class TestRefreshInventory:
    def test_refresh_returns_self(self, completed_tree_inventory):
        refreshed = completed_tree_inventory.refresh()
        assert refreshed is completed_tree_inventory
        assert refreshed.id == completed_tree_inventory.id


class TestUpdateInventory:
    def test_update_name(self, test_domain, throwaway_inventory):
        # update() mutates in place and returns self (chains)
        updated = throwaway_inventory.update(name="updated_name")
        assert updated is throwaway_inventory
        assert throwaway_inventory.name == "updated_name"
        assert get_inventory(test_domain, throwaway_inventory.id).name == "updated_name"

    def test_update_tags(self, throwaway_inventory):
        throwaway_inventory.update(tags=["updated"])
        assert throwaway_inventory.tags == ["updated"]

    def test_update_no_fields_makes_no_api_call(self, throwaway_inventory):
        assert throwaway_inventory.update() is throwaway_inventory


class TestDuplicate:
    def test_duplicate_is_a_clone(self, real_dispatch, completed_tree_inventory):
        copy = completed_tree_inventory.duplicate(name="duplicate_test")
        assert copy.id != completed_tree_inventory.id
        assert copy.name == "duplicate_test"
        # The copy job byte-copies the data rather than re-deriving it, so
        # the finished copy carries the source's checksum verbatim
        copy.wait()
        assert copy.status == JobStatus.COMPLETED
        assert copy.checksum == completed_tree_inventory.checksum
        copy.delete()


class TestApplyModifications:
    def test_apply_modifications_rederives_in_place(
        self, real_dispatch, completed_throwaway_inventory
    ):
        copy = completed_throwaway_inventory
        # Rules need at least one condition; height > 0 matches every tree
        modification = InventoryModification(
            conditions=[
                InventoryModificationCondition(
                    attribute=InventoryAttribute.HEIGHT,
                    operator=Operator.GT,
                    value=0,
                )
            ],
            actions=[
                InventoryModificationAction(
                    attribute=InventoryAttribute.HEIGHT,
                    modifier=Modifier.MULTIPLY,
                    value=0.9,
                )
            ],
        )
        original_checksum = copy.checksum

        modified = copy.apply_modifications([modification])

        assert modified is copy  # in place: same object, same id
        assert copy.status == JobStatus.PENDING
        assert copy.modifications == []  # ledger grows only after completion
        assert copy.checksum != original_checksum  # rotates at dispatch
        copy.wait()
        assert copy.status == JobStatus.COMPLETED
        assert len(copy.modifications) == 1
        assert copy.checksum != original_checksum  # data was re-derived

    def test_requires_completed_source(self, test_domain, completed_pim_grid):
        inventory = create_tree_inventory_from_pim_grid(
            test_domain, completed_pim_grid, seed=42
        )
        if inventory.status == JobStatus.COMPLETED:
            inventory.delete()
            pytest.skip("inventory completed too quickly to test the guard")
        with pytest.raises(ValueError, match="apply modifications"):
            inventory.apply_modifications([])
        inventory.delete()


class TestApplyTreatments:
    def test_apply_treatments_rederives_in_place(
        self, real_dispatch, completed_throwaway_inventory
    ):
        copy = completed_throwaway_inventory
        original_checksum = copy.checksum

        treated = copy.apply_treatments([basal_area_treatment("from_below", 25.0)])

        assert treated is copy  # in place: same object, same id
        assert copy.status == JobStatus.PENDING
        assert copy.treatments == []  # ledger grows only after completion
        assert copy.checksum != original_checksum  # rotates at dispatch
        copy.wait()
        assert copy.status == JobStatus.COMPLETED
        assert len(copy.treatments) == 1
        assert copy.checksum != original_checksum  # data was re-derived

    def test_requires_completed_source(self, test_domain, completed_pim_grid):
        inventory = create_tree_inventory_from_pim_grid(
            test_domain, completed_pim_grid, seed=42
        )
        if inventory.status == JobStatus.COMPLETED:
            inventory.delete()
            pytest.skip("inventory completed too quickly to test the guard")
        with pytest.raises(ValueError, match="apply treatments"):
            inventory.apply_treatments([diameter_treatment("from_below", 10.0)])
        inventory.delete()


class TestCrownSpacingTreatment:
    @pytest.fixture(scope="class")
    def completed_segmented_chm_inventory(self, test_domain, completed_fine_chm_grid):
        """A completed, untreated CHM inventory with a ``crown_radius`` column."""
        with real_dispatch_client():
            inventory = create_tree_inventory_from_chm_grid(
                test_domain,
                completed_fine_chm_grid,
                crown_segmentation={},
                name="throwaway_segmented_chm_inventory",
            )
            inventory.wait()
        yield inventory
        inventory.delete()

    def test_apply_default_crown_spacing_to_pim_inventory(
        self, real_dispatch, completed_tree_inventory
    ):
        copy = completed_tree_inventory.duplicate(name="throwaway_crown_spacing")
        copy.wait()
        try:
            copy.apply_treatments([crown_spacing_treatment(3.0)])
            copy.wait()
            assert copy.status == JobStatus.COMPLETED
            assert len(copy.treatments) == 1
            treatment = copy.treatments[0]
            assert isinstance(treatment, InventoryCrownSpacingTreatment)
            assert treatment.value == 3.0
            assert (
                0
                < len(copy.to_dataframe())
                < len(completed_tree_inventory.to_dataframe())
            )
        finally:
            copy.delete()

    def test_chm_create_with_height_ranked_crown_radius_spacing(
        self,
        real_dispatch,
        test_domain,
        completed_fine_chm_grid,
        completed_segmented_chm_inventory,
    ):
        treated = create_tree_inventory_from_chm_grid(
            test_domain,
            completed_fine_chm_grid,
            crown_segmentation={},
            treatments=[
                crown_spacing_treatment(
                    3.0, rank_by="height", max_crown_radius_column="crown_radius"
                )
            ],
            name="throwaway_crown_spaced_chm_inventory",
        )
        try:
            treated.wait()
            assert treated.status == JobStatus.COMPLETED
            assert isinstance(treated.treatments[0], InventoryCrownSpacingTreatment)
            assert (
                0
                < len(treated.to_dataframe())
                < len(completed_segmented_chm_inventory.to_dataframe())
            )
        finally:
            treated.delete()

    def test_apply_to_segmented_chm_inventory(
        self, real_dispatch, completed_segmented_chm_inventory
    ):
        copy = completed_segmented_chm_inventory.duplicate(
            name="throwaway_crown_spacing_chm"
        )
        copy.wait()
        try:
            copy.apply_treatments(
                [
                    crown_spacing_treatment(
                        3.0, rank_by="height", max_crown_radius_column="crown_radius"
                    )
                ]
            )
            copy.wait()
            assert copy.status == JobStatus.COMPLETED
            assert (
                0
                < len(copy.to_dataframe())
                < len(completed_segmented_chm_inventory.to_dataframe())
            )
        finally:
            copy.delete()

    def test_dbh_ranked_spacing_rejected_at_chm_create(
        self, test_domain, completed_fine_chm_grid
    ):
        # CHM stem isolation produces no dbh, so the default dbh rank and
        # purves radius have nothing to read.
        with pytest.raises(UnprocessableEntityException):
            create_tree_inventory_from_chm_grid(
                test_domain,
                completed_fine_chm_grid,
                crown_segmentation={},
                treatments=[crown_spacing_treatment(3.0)],
            )

    def test_dbh_treatment_rejected_on_chm_apply(
        self, completed_segmented_chm_inventory
    ):
        with pytest.raises(UnprocessableEntityException):
            completed_segmented_chm_inventory.apply_treatments(
                [diameter_treatment("from_below", 10.0)]
            )


class TestModificationBuilders:
    def test_remove_trees_at_creation(
        self, real_dispatch, test_domain, completed_pim_grid, completed_tree_inventory
    ):
        # Verify the builders independently through the create-time path. Use
        # the same seed as the unmodified fixture so removing dbh < 10 must
        # yield strictly fewer trees.
        modified = create_tree_inventory_from_pim_grid(
            test_domain,
            completed_pim_grid,
            seed=42,
            modifications=[remove_trees(tree_attribute("dbh", "<", 10))],
            name="throwaway_modified",
        )
        modified.wait()
        assert modified.status == JobStatus.COMPLETED
        assert (
            0
            < len(modified.to_dataframe())
            < len(completed_tree_inventory.to_dataframe())
        )
        modified.delete()

    def test_feature_masks_at_creation(
        self, monkeypatch, test_domain, completed_pim_grid, completed_road_feature
    ):
        # The road mask is submitted as a remove-trees rule after the
        # caller's own modifications
        captured = {}
        original = inventories.create_pim_inventory.sync_detailed

        def spy(domain_id, *, client, body):
            captured["body"] = body
            return original(domain_id, client=client, body=body)

        monkeypatch.setattr(inventories.create_pim_inventory, "sync_detailed", spy)
        inventory = create_tree_inventory_from_pim_grid(
            test_domain,
            completed_pim_grid,
            seed=42,
            modifications=[remove_trees(tree_attribute("dbh", "<", 10))],
            feature_masks=[completed_road_feature],
            name="throwaway_feature_masked",
        )
        inventory.delete()
        sent = [m.to_dict() for m in captured["body"].modifications]
        assert len(sent) == 2
        assert sent[1]["conditions"][0]["feature_id"] == completed_road_feature.id
        assert sent[1]["actions"] == [{"modifier": "remove"}]


def _created_inventory_response(domain_id):
    return Response(
        status_code=HTTPStatus.CREATED,
        content=b"",
        headers={},
        parsed=InventoryModel(
            id="inventory-id",
            domain_id=domain_id,
            type_=InventoryType.TREE,
            status=JobStatus.PENDING,
            source=InventorySource(),
        ),
    )


class TestCreateTreeInventoryFromChmGridRequest:
    @pytest.fixture
    def captured(self, monkeypatch):
        captured = {}

        def fake_create(domain_id, *, client, body):
            captured.update(domain_id=domain_id, body=body.to_dict())
            return _created_inventory_response(domain_id)

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.create_chm_inventory.sync_detailed",
            fake_create,
        )
        return captured

    def test_omits_crown_segmentation_by_default(self, captured):
        create_tree_inventory_from_chm_grid("domain-id", "chm-id")
        assert "crown_segmentation" not in captured["body"]

    def test_empty_mapping_uses_api_defaults(self, captured):
        create_tree_inventory_from_chm_grid(
            "domain-id", "chm-id", crown_segmentation={}
        )
        assert captured["body"]["crown_segmentation"] == {}

    def test_crown_segmentation_model(self, captured):
        create_tree_inventory_from_chm_grid(
            "domain-id",
            "chm-id",
            crown_segmentation=ChmInventoryCrownSegmentation(max_crown_radius=6.0),
        )
        assert captured["body"]["crown_segmentation"]["max_crown_radius"] == 6.0

    def test_rejects_other_crown_segmentation_types(self, captured):
        with pytest.raises(ValueError, match="ChmInventoryCrownSegmentation"):
            create_tree_inventory_from_chm_grid(
                "domain-id", "chm-id", crown_segmentation=True
            )
        assert captured == {}

    def test_crown_spacing_treatment_sent(self, captured):
        create_tree_inventory_from_chm_grid(
            "domain-id",
            "chm-id",
            crown_segmentation={},
            treatments=[
                crown_spacing_treatment(
                    3.0, rank_by="height", max_crown_radius_column="crown_radius"
                )
            ],
        )
        assert captured["body"]["treatments"] == [
            {
                "metric": "crown_spacing",
                "value": 3.0,
                "rank_by": "height",
                "max_crown_radius_source": {
                    "type": "inventory_column",
                    "column": "crown_radius",
                },
            }
        ]

    def test_vwf_defaults(self, captured):
        create_tree_inventory_from_chm_grid(
            "domain-id", "chm-id", algorithm=StemIsolationVwf()
        )
        algorithm = captured["body"]["algorithm"]
        assert algorithm["name"] == "vwf"
        assert algorithm["crown_ratio"] == 0.05
        assert algorithm["crown_offset"] == 3.0


class TestCreateTreeInventoryFromFileColumns:
    def test_crown_radius_mapping(self, monkeypatch, tmp_path):
        path = tmp_path / "trees.csv"
        path.write_text("x,y,height,CR_M\n1,2,10,1.5\n")
        captured = {}

        def fake_create(domain_id, *, client, body):
            captured["body"] = body.to_dict()
            return Response(
                status_code=HTTPStatus.CREATED,
                content=b"",
                headers={},
                parsed=SimpleNamespace(
                    upload=None,
                    inventory=_created_inventory_response(domain_id).parsed,
                ),
            )

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.create_inventory_upload.sync_detailed",
            fake_create,
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.put_upload", lambda upload, path: None
        )

        create_tree_inventory_from_file(
            "domain-id", str(path), columns={"crown_radius": "CR_M"}
        )

        assert captured["body"]["columns"] == {"crown_radius": "CR_M"}


class TestVoxelizeRequest:
    @staticmethod
    def _inventory():
        return Inventory(
            id="inventory-id",
            domain_id="domain-id",
            type_=InventoryType.TREE,
            status=JobStatus.COMPLETED,
            source=InventorySource(),
        )

    @staticmethod
    def _crown_feature(feature_type="crown"):
        return Feature.from_dict(
            {
                "id": "feature-id",
                "domain_id": "domain-id",
                "type": feature_type,
                "status": "completed",
                "source": {},
            }
        )

    @pytest.fixture
    def captured(self, monkeypatch):
        captured = {}

        def fake_create(domain_id, *, client, body):
            captured.update(domain_id=domain_id, body=body.to_dict())
            return Response(
                status_code=HTTPStatus.CREATED,
                content=b"",
                headers={},
                parsed=Grid.from_dict(
                    {
                        "id": "grid-id",
                        "domain_id": domain_id,
                        "status": "pending",
                        "source": {},
                        "bands": [],
                    }
                ),
            )

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.client_library.api.grids.create_tree_inventory_grid.sync_detailed",
            fake_create,
        )
        return captured

    def test_omitted_fields_are_not_sent(self, captured):
        self._inventory().voxelize()
        assert "crown_geometry_source" not in captured["body"]
        assert "max_bulk_density" not in captured["body"]

    @pytest.mark.parametrize(
        "source",
        [
            "feature-id",
            CrownFeatureCrownGeometrySource(feature_id="feature-id"),
            "crown_feature_object",
        ],
    )
    def test_crown_feature_source(self, captured, source):
        if source == "crown_feature_object":
            source = self._crown_feature()
        self._inventory().voxelize(crown_geometry_source=source)
        assert captured["body"]["crown_geometry_source"] == {
            "type": "crown_feature",
            "feature_id": "feature-id",
        }

    def test_parametric_string(self, captured):
        self._inventory().voxelize(crown_geometry_source="parametric")
        assert captured["body"]["crown_geometry_source"] == {"type": "parametric"}

    def test_other_string_is_a_feature_id(self, captured):
        feature_id = uuid4().hex
        self._inventory().voxelize(crown_geometry_source=feature_id)
        assert captured["body"]["crown_geometry_source"] == {
            "type": "crown_feature",
            "feature_id": feature_id,
        }

    def test_parametric_source(self, captured):
        self._inventory().voxelize(
            crown_geometry_source=ParametricCrownGeometrySource()
        )
        assert captured["body"]["crown_geometry_source"] == {"type": "parametric"}

    def test_rejects_non_crown_feature(self, captured):
        with pytest.raises(ValueError, match="crown Feature"):
            self._inventory().voxelize(
                crown_geometry_source=self._crown_feature("road")
            )
        assert captured == {}

    def test_max_bulk_density_sent(self, captured):
        self._inventory().voxelize(max_bulk_density=2.0)
        assert captured["body"]["max_bulk_density"] == 2.0

    @pytest.mark.parametrize(
        "status_code, exception",
        [
            (HTTPStatus.NOT_FOUND, NotFoundException),
            (HTTPStatus.UNPROCESSABLE_ENTITY, UnprocessableEntityException),
        ],
    )
    def test_crown_feature_errors_are_typed(self, monkeypatch, status_code, exception):
        # The spec does not document the 404, so the generated client
        # returns it unparsed; expect() must still raise a typed error.
        detail = "Feature 'feature-id' not found."

        def fake_create(domain_id, *, client, body):
            return Response(
                status_code=status_code,
                content=json.dumps({"detail": detail}).encode(),
                headers={},
                parsed=None,
            )

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.client_library.api.grids.create_tree_inventory_grid.sync_detailed",
            fake_create,
        )
        with pytest.raises(exception) as exc_info:
            self._inventory().voxelize(crown_geometry_source="feature-id")
        assert exc_info.value.detail == detail


class TestMeasuredCrowns:
    def test_chm_inventory_has_tree_id(self, completed_chm_inventory):
        keys = [column.key for column in completed_chm_inventory.columns]
        assert "tree_id" in keys

    def test_crown_segmentation_adds_crown_radius(
        self, real_dispatch, test_domain, completed_fine_chm_grid
    ):
        inventory = create_tree_inventory_from_chm_grid(
            test_domain,
            completed_fine_chm_grid,
            crown_segmentation={},
            name="throwaway_segmented_chm_inventory",
        )
        inventory.wait()
        keys = [column.key for column in inventory.columns]
        assert "crown_radius" in keys
        inventory.delete()

    def test_voxelize_with_crown_feature(
        self,
        real_dispatch,
        test_domain,
        completed_chm_inventory,
        completed_crown_feature,
    ):
        # A CHM inventory has only x, y, height; GDAM imputes the rest and
        # keeps tree_id, so its trees still match the crowns.
        inventory = create_tree_inventory_with_gdam_allometry(
            test_domain, completed_chm_inventory, name="throwaway_gdam"
        )
        inventory.wait()
        voxels = inventory.voxelize(
            horizontal_resolution_m=2.0,
            vertical_resolution_m=1.0,
            crown_geometry_source=completed_crown_feature,
            max_bulk_density=2.0,
            name="throwaway_measured_voxels",
        )
        assert voxels.source["crown_geometry_source"] == {
            "type": "crown_feature",
            "feature_id": completed_crown_feature.id,
        }
        assert voxels.source["max_bulk_density"] == 2.0
        voxels.wait()
        counts = voxels.source["crown_geometry_counts"]
        assert set(counts) == {
            "measured",
            "parametric_no_crown",
            "parametric_stem_outside_crown",
            "parametric_no_volume",
        }
        assert counts["measured"] > 0
        voxels.delete()
        inventory.delete()

    def test_missing_crown_feature(self, completed_tree_inventory):
        with pytest.raises(NotFoundException):
            completed_tree_inventory.voxelize(crown_geometry_source=uuid4().hex)

    def test_non_positive_max_bulk_density_rejected(self, completed_tree_inventory):
        with pytest.raises(UnprocessableEntityException):
            completed_tree_inventory.voxelize(max_bulk_density=0)

    def test_non_crown_feature_rejected(
        self, completed_tree_inventory, completed_road_feature
    ):
        with pytest.raises(UnprocessableEntityException, match="crown Feature"):
            completed_tree_inventory.voxelize(
                crown_geometry_source=completed_road_feature.id
            )


class TestVoxelize:
    def test_voxelize_returns_new_pending_grid(self, completed_tree_inventory):
        voxels = completed_tree_inventory.voxelize(
            horizontal_resolution_m=2.0,
            vertical_resolution_m=1.0,
            name="throwaway_voxels",
        )
        assert isinstance(voxels, Grid)
        assert voxels.domain_id == completed_tree_inventory.domain_id
        assert voxels.status in (JobStatus.PENDING, JobStatus.RUNNING)
        voxels.delete()

    def test_resolution_args_must_be_given_together(self, completed_tree_inventory):
        with pytest.raises(ValueError, match="together"):
            completed_tree_inventory.voxelize(horizontal_resolution_m=2.0)

    def test_requires_completed_source(self, test_domain, completed_pim_grid):
        inventory = create_tree_inventory_from_pim_grid(
            test_domain, completed_pim_grid, seed=42
        )
        if inventory.status == JobStatus.COMPLETED:
            inventory.delete()
            pytest.skip("inventory completed too quickly to test the guard")
        with pytest.raises(ValueError, match="voxelize"):
            inventory.voxelize()
        inventory.delete()


class TestExport:
    def test_export_returns_pending_export(self, completed_tree_inventory):
        export = completed_tree_inventory.export(format="csv")
        assert len(export.id) > 0
        assert export.domain_id == completed_tree_inventory.domain_id
        assert export.status in (
            JobStatus.PENDING,
            JobStatus.RUNNING,
            JobStatus.COMPLETED,
        )

    def test_invalid_format(self, completed_tree_inventory):
        with pytest.raises(UnprocessableEntityException):
            completed_tree_inventory.export(format="shapefile")


def _parquet_bytes(frame):
    buffer = io.BytesIO()
    frame.to_parquet(buffer, index=False)
    return buffer.getvalue()


def _zip_bytes(members):
    """Build a zip archive from ``{member name: bytes}``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buffer.getvalue()


class _FakeExportApi:
    """Stands in for the export endpoints and the signed-URL download.

    Records the create request, the deletes, and where the archive was
    downloaded to, so tests can assert on cleanup.
    """

    EXPORT_ID = "export-id"

    def __init__(
        self,
        monkeypatch,
        archive=b"",
        final_status=JobStatus.COMPLETED,
        error=None,
        download_error=None,
    ):
        self.archive = archive
        self.final_status = final_status
        self.error = error
        self.download_error = download_error
        self.created = []
        self.deleted = []
        self.downloads = []

        client = object()
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: client
        )
        monkeypatch.setattr("fastfuels_sdk.v2.exports.ensure_client", lambda: client)
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.create_inventory_export.sync_detailed",
            self._create,
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.exports.get_export_endpoint.sync_detailed", self._get
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.exports.delete_export.sync_detailed", self._delete
        )
        monkeypatch.setattr("fastfuels_sdk.v2.exports.requests.get", self._download)

    def _model(self, status):
        completed = status == JobStatus.COMPLETED
        return ExportModel(
            id=self.EXPORT_ID,
            domain_id="domain-id",
            status=status,
            source=ExportSource(),
            signed_url=(
                "https://storage.example/export-id/export.zip" if completed else UNSET
            ),
            error=self.error if self.error is not None else UNSET,
        )

    def _create(self, domain_id, inventory_id, format, *, client, body):
        self.created.append((domain_id, inventory_id, format, body))
        return Response(
            status_code=HTTPStatus.CREATED,
            content=b"",
            headers={},
            parsed=self._model(JobStatus.PENDING),
        )

    def _get(self, export_id, *, client):
        return Response(
            status_code=HTTPStatus.OK,
            content=b"",
            headers={},
            parsed=self._model(self.final_status),
        )

    def _delete(self, export_id, *, client):
        self.deleted.append(export_id)
        return Response(
            status_code=HTTPStatus.NO_CONTENT, content=b"", headers={}, parsed=None
        )

    def _download(self, url, stream=False):
        api = self

        class _Download:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def raise_for_status(self):
                if api.download_error is not None:
                    raise api.download_error

            def iter_content(self, chunk_size):
                yield api.archive

        return _Download()


class TestToDataFrame:
    """Offline tests: the export endpoints and the download are faked."""

    @staticmethod
    def _inventory():
        return Inventory(
            id="inventory-id",
            domain_id="domain-id",
            type_=InventoryType.TREE,
            status=JobStatus.COMPLETED,
            source=InventorySource(),
        )

    @staticmethod
    def _trees():
        return pd.DataFrame(
            {
                "tree_id": pd.array([1, 2, 3], dtype="int32"),
                "x": [1.0, 2.0, 3.0],
                "height": [10.0, 20.0, 30.0],
            }
        )

    @staticmethod
    def _record_local_paths(monkeypatch):
        """Record each path that the archive is downloaded to."""
        from fastfuels_sdk.v2.exports import Export

        paths = []
        original = Export.to_file

        def recording_to_file(self, path):
            paths.append(path)
            return original(self, path)

        monkeypatch.setattr(Export, "to_file", recording_to_file)
        return paths

    def test_returns_rows_from_parquet(self, monkeypatch):
        trees = self._trees()
        _FakeExportApi(
            monkeypatch, archive=_zip_bytes({"export.parquet": _parquet_bytes(trees)})
        )

        result = self._inventory().to_dataframe()

        pd.testing.assert_frame_equal(result, trees)

    def test_columns_reach_export_request(self, monkeypatch):
        trees = self._trees()[["x", "height"]]
        api = _FakeExportApi(
            monkeypatch, archive=_zip_bytes({"export.parquet": _parquet_bytes(trees)})
        )

        self._inventory().to_dataframe(columns=["x", "height"])

        [(domain_id, inventory_id, format, body)] = api.created
        assert (domain_id, inventory_id) == ("domain-id", "inventory-id")
        assert format == InventoryExportFormat.PARQUET
        assert body.columns == ["x", "height"]

    def test_all_columns_when_columns_omitted(self, monkeypatch):
        api = _FakeExportApi(
            monkeypatch,
            archive=_zip_bytes({"export.parquet": _parquet_bytes(self._trees())}),
        )

        self._inventory().to_dataframe()

        assert api.created[0][3].columns is UNSET

    def test_reads_every_parquet_member_in_name_order(self, monkeypatch):
        trees = self._trees()
        _FakeExportApi(
            monkeypatch,
            archive=_zip_bytes(
                {
                    "part-1.parquet": _parquet_bytes(trees.iloc[2:]),
                    "notes.txt": b"not parquet",
                    "part-0.parquet": _parquet_bytes(trees.iloc[:2]),
                }
            ),
        )

        result = self._inventory().to_dataframe()

        pd.testing.assert_frame_equal(result, trees)

    def test_empty_inventory_keeps_columns_and_dtypes(self, monkeypatch):
        empty = self._trees().iloc[0:0]
        _FakeExportApi(
            monkeypatch, archive=_zip_bytes({"export.parquet": _parquet_bytes(empty)})
        )

        result = self._inventory().to_dataframe()

        assert result.empty
        assert list(result.columns) == ["tree_id", "x", "height"]
        assert list(result.dtypes.astype(str)) == ["int32", "float64", "float64"]

    def test_deletes_export_after_successful_read(self, monkeypatch):
        api = _FakeExportApi(
            monkeypatch,
            archive=_zip_bytes({"export.parquet": _parquet_bytes(self._trees())}),
        )

        self._inventory().to_dataframe()

        assert api.deleted == [_FakeExportApi.EXPORT_ID]

    @pytest.mark.parametrize(
        "fake_kwargs, expected",
        [
            pytest.param(
                {"download_error": requests.HTTPError("403 Forbidden")},
                requests.HTTPError,
                id="download fails",
            ),
            pytest.param(
                {"archive": b"not a zip archive"},
                zipfile.BadZipFile,
                id="archive unreadable",
            ),
            pytest.param(
                {"archive": _zip_bytes({"export.parquet": b"not parquet"})},
                pa.ArrowInvalid,
                id="parquet unreadable",
            ),
            pytest.param(
                {"archive": _zip_bytes({"readme.txt": b"no parquet here"})},
                ValueError,
                id="no parquet member",
            ),
        ],
    )
    def test_deletes_export_when_a_later_step_fails(
        self, monkeypatch, fake_kwargs, expected
    ):
        api = _FakeExportApi(monkeypatch, **fake_kwargs)

        with pytest.raises(expected):
            self._inventory().to_dataframe()

        assert api.deleted == [_FakeExportApi.EXPORT_ID]

    @pytest.mark.parametrize(
        "fake_kwargs",
        [
            pytest.param(
                {"archive": _zip_bytes({"export.parquet": _parquet_bytes(_trees())})},
                id="success",
            ),
            pytest.param(
                {"download_error": requests.HTTPError("403 Forbidden")},
                id="download fails",
            ),
            pytest.param({"archive": b"not a zip archive"}, id="read fails"),
        ],
    )
    def test_removes_local_file(self, monkeypatch, fake_kwargs):
        _FakeExportApi(monkeypatch, **fake_kwargs)
        paths = self._record_local_paths(monkeypatch)

        try:
            self._inventory().to_dataframe()
        except Exception:
            pass

        [path] = paths
        assert not path.exists()
        assert not path.parent.exists()

    def test_failed_export_job_raises_job_failed_error(self, monkeypatch):
        api = _FakeExportApi(
            monkeypatch,
            final_status=JobStatus.FAILED,
            error=JobError(code="INVENTORY_LOAD_ERROR", message="Failed to load"),
        )
        paths = self._record_local_paths(monkeypatch)

        with pytest.raises(JobFailedError, match="INVENTORY_LOAD_ERROR") as raised:
            self._inventory().to_dataframe()

        assert raised.value.code == "INVENTORY_LOAD_ERROR"
        assert paths == []
        assert api.deleted == [_FakeExportApi.EXPORT_ID]


class TestInventoryData:
    @staticmethod
    def _inventory():
        return Inventory(
            id="inventory-id",
            domain_id="domain-id",
            type_=InventoryType.TREE,
            status=JobStatus.COMPLETED,
            source=InventorySource(),
        )

    def test_get_data_partition_passes_json_orientation(self, monkeypatch):
        captured = {}

        def fake_get(domain_id, inventory_id, partition_index, **kwargs):
            captured.update(
                domain_id=domain_id,
                inventory_id=inventory_id,
                partition_index=partition_index,
                **kwargs,
            )
            return Response(
                status_code=HTTPStatus.OK,
                content=b"",
                headers={},
                parsed=InventoryDataResponse(
                    partition=partition_index,
                    num_rows=1,
                    columns=["height"],
                    data=[{"height": 12.0}],
                ),
            )

        client = object()
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: client
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.get_inventory_data_json.sync_detailed",
            fake_get,
        )

        partition = self._inventory().get_data_partition(
            2, columns=["height"], json_orientation="records"
        )

        assert partition.data == [{"height": 12.0}]
        assert captured == {
            "domain_id": "domain-id",
            "inventory_id": "inventory-id",
            "partition_index": 2,
            "client": client,
            "json_orientation": InventoryJsonOrientation.RECORDS,
            "columns": "height",
        }

    def test_get_data_partition_passes_unknown_orientation_through(self, monkeypatch):
        """The API validates it, so an orientation added later can still be sent."""
        captured = {}

        def fake_get(domain_id, inventory_id, partition_index, **kwargs):
            captured.update(kwargs)
            return Response(
                status_code=HTTPStatus.OK,
                content=b"",
                headers={},
                parsed=InventoryDataResponse(
                    partition=partition_index, num_rows=0, columns=[], data=[]
                ),
            )

        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.ensure_client", lambda: object()
        )
        monkeypatch.setattr(
            "fastfuels_sdk.v2.inventories.get_inventory_data_json.sync_detailed",
            fake_get,
        )

        self._inventory().get_data_partition(0, json_orientation="columns")

        assert captured["json_orientation"].name == "UNKNOWN"
        assert captured["json_orientation"] == "columns"

    def test_get_data_metadata(self, completed_tree_inventory):
        metadata = completed_tree_inventory.get_data_metadata()
        assert metadata.inventory_id == completed_tree_inventory.id
        assert metadata.num_partitions >= 1
        assert metadata.total_rows > 0
        assert len(metadata.columns) > 0

    def test_get_data_partition(self, completed_tree_inventory):
        # metadata.columns can carry a __null_dask_index__ backend artifact
        # that the partition responses correctly omit, so compare as subset
        metadata = completed_tree_inventory.get_data_metadata()
        partition = completed_tree_inventory.get_data_partition(0)
        assert partition.partition == 0
        assert partition.num_rows == metadata.partitions[0].num_rows
        assert set(partition.columns) <= set(metadata.columns)
        assert "height" in partition.columns
        assert len(partition.data) == partition.num_rows

    def test_get_data_partition_records(self, completed_tree_inventory):
        partition = completed_tree_inventory.get_data_partition(
            0, columns=["height"], json_orientation="records"
        )

        assert partition.columns == ["height"]
        assert len(partition.data) == partition.num_rows
        assert set(partition.data[0]) == {"height"}

    def test_to_dataframe(self, real_dispatch, completed_tree_inventory):
        metadata = completed_tree_inventory.get_data_metadata()
        trees = completed_tree_inventory.to_dataframe()
        assert isinstance(trees, pd.DataFrame)
        assert len(trees) == metadata.total_rows
        assert set(trees.columns) <= set(metadata.columns)
        assert {"x", "y", "height"} <= set(trees.columns)

    def test_to_dataframe_column_subset(self, real_dispatch, completed_tree_inventory):
        metadata = completed_tree_inventory.get_data_metadata()
        subset = metadata.columns[:2]
        trees = completed_tree_inventory.to_dataframe(columns=subset)
        assert list(trees.columns) == subset

    def test_to_dataframe_matches_csv_export(
        self,
        real_dispatch,
        completed_tree_inventory,
        completed_inventory_csv_export,
        tmp_path,
    ):
        # Ground-truth check for to_dataframe: the records it loads from the
        # data partitions must match the same inventory the server renders to
        # a CSV and we read back with pandas. Row order is not guaranteed and
        # the CSV round-trips floats through text, so compare order- and
        # precision-independently: equal row count, shared columns, and the
        # same multiset of values per column. Reuses the export fixture.
        path = completed_inventory_csv_export.to_file(tmp_path / "trees.csv")
        from_csv = pd.read_csv(path)
        from_api = completed_tree_inventory.to_dataframe()

        shared = sorted(set(from_api.columns) & set(from_csv.columns))
        assert {"x", "y", "height"} <= set(shared)
        assert len(from_api) == len(from_csv)

        for column in shared:
            api_values = from_api[column].to_numpy()
            if not np.issubdtype(api_values.dtype, np.number):
                continue  # presence is already asserted via `shared`
            assert np.allclose(
                np.sort(api_values.astype(float)),
                np.sort(from_csv[column].to_numpy(dtype=float)),
                rtol=1e-4,
                atol=1e-4,
                equal_nan=True,
            )


class TestListInventories:
    def test_list_in_domain(self, test_domain, completed_tree_inventory):
        inventory_ids = [i.id for i in list_inventories(test_domain)]
        assert completed_tree_inventory.id in inventory_ids

    def test_list_cross_domain(self, completed_tree_inventory):
        # No domain: list inventories across all the user's domains. The SDK
        # returns one page at a time, so search subsequent pages when the
        # account has more than the default page size of 100 inventories.
        for page in range(100):
            inventories = list_inventories(
                page=page,
                size=100,
                sort_by="created_on",
                sort_order="descending",
            )
            if completed_tree_inventory.id in [i.id for i in inventories]:
                return
            if len(inventories) < 100:
                break

        pytest.fail(
            f"Inventory {completed_tree_inventory.id} was not found in the "
            "cross-domain inventory pages."
        )

    def test_filter_by_tag(self, test_domain, completed_tree_inventory):
        tagged = list_inventories(test_domain, tag="test")
        assert completed_tree_inventory.id in [i.id for i in tagged]

    def test_invalid_sort_field(self):
        with pytest.raises(UnprocessableEntityException):
            list_inventories(sort_by="not_a_field")


class TestToJson:
    def test_to_json(self, completed_tree_inventory):
        inventory_dict = json.loads(completed_tree_inventory.to_json())
        assert inventory_dict["id"] == completed_tree_inventory.id
        assert inventory_dict["domain_id"] == completed_tree_inventory.domain_id


class TestDeleteInventory:
    def test_delete(self, test_domain, completed_tree_inventory):
        inventory = completed_tree_inventory.duplicate(name="delete_test")
        inventory.delete()

        with pytest.raises(NotFoundException):
            Inventory.from_id(test_domain.id, inventory.id)

        with pytest.raises(NotFoundException):
            inventory.delete()
