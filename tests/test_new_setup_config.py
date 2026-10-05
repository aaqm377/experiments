from pathlib import Path
import tempfile
import unittest

import yaml

from functions.main_hub.config_builder import (
    build_master_config_preview,
    discover_config_modules,
    module_catalog_by_key,
)
from functions.main_hub.integrated_setup import (
    create_setup_draft, propose_setup, save_integrated_setup,
)


class NewSetupConfigTests(unittest.TestCase):
    def test_unsaved_run_preview_and_atomic_save_use_draft_name_and_geometry(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "261005_config_test_r1"
            preview = build_master_config_preview(
                target,
                plate_format=6,
                data_import=catalog["data_import:platereader_snap:extract_2_wavelengths_snap_data"],
                df_transform=catalog["df_transform:data_transform:df_transform_data"],
                plotting=catalog["plotting:lum_graph:plot_lum_graph"],
            )
            self.assertFalse(target.exists())
            self.assertTrue(preview.valid, preview.issues)
            self.assertEqual(preview.config["data_file"], f"{target.name}.xlsx")
            self.assertEqual(preview.config["data_import"]["params"]["row_num"], 2)
            proposal = propose_setup(mode="new", run_date="261005", family="config_test", existing_runs=[])
            draft = create_setup_draft(proposal, plate_format=6, num_plates=1)
            # Save through the existing atomic creation service, without processing data.
            result = save_integrated_setup(
                draft, experiment_root=Path(tmp), master_config_text=preview.yaml_text,
            )
            saved = yaml.safe_load((result.run_path / "master_config.yaml").read_text())
            self.assertEqual(saved, preview.config)
