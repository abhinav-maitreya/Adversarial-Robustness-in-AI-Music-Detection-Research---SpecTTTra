"""
Automated workflow verification script for SONICS Data Processing Tool.
Validates all dataset validation rules, error handling edge-cases,
ratio calculations, metadata CSV generation, and perturbation audio processing.
"""

import os
import shutil
import unittest
from dataset_manager import (
    validate_sonics_directory, parse_division_ratio,
    validate_saving_directory, select_and_export_subset
)
from audio_processor import process_single_audio_file


class TestSonicsWorkflow(unittest.TestCase):
    def setUp(self):
        self.sonics_dir = "sample_sonics_dataset"
        self.test_output_dir = "test_output_run"
        if os.path.exists(self.test_output_dir):
            shutil.rmtree(self.test_output_dir)
        os.makedirs(self.test_output_dir, exist_ok=True)

    def tearDown(self):
        if os.path.exists(self.test_output_dir):
            shutil.rmtree(self.test_output_dir)

    def test_01_sonics_validation(self):
        res = validate_sonics_directory(self.sonics_dir)
        self.assertTrue(res["valid"])
        self.assertEqual(res["real_count"], 10)
        self.assertEqual(res["fake_count"], 10)

        # Invalid path
        invalid_res = validate_sonics_directory("non_existent_folder")
        self.assertFalse(invalid_res["valid"])

    def test_02_ratio_parsing(self):
        # Whole number division: 12 tracks, 1 by 1 -> 6 real, 6 fake
        real_c, fake_c = parse_division_ratio("1 by 1", 12)
        self.assertEqual(real_c, 6)
        self.assertEqual(fake_c, 6)

        # Whole number division: 12 tracks, 1 by 2 -> 4 real, 8 fake
        real_c, fake_c = parse_division_ratio("1:2", 12)
        self.assertEqual(real_c, 4)
        self.assertEqual(fake_c, 8)

        # Decimal error check: 10 tracks, 1 by 2 -> 3.33 real -> ValueError
        with self.assertRaises(ValueError) as ctx:
            parse_division_ratio("1 by 2", 10)
        self.assertIn("enter ratio which divides the songs in whole numbers", str(ctx.exception))

    def test_03_saving_dir_not_empty(self):
        # Place a dummy file in output dir
        dummy_file = os.path.join(self.test_output_dir, "dummy.txt")
        with open(dummy_file, "w") as f:
            f.write("test")

        with self.assertRaises(ValueError) as ctx:
            validate_saving_directory(self.test_output_dir)
        self.assertEqual(str(ctx.exception), "saving directory not empty")

    def test_04_subset_export_and_csv(self):
        save_target = os.path.join(self.test_output_dir, "clean_dataset")
        result = select_and_export_subset(
            sonics_dir=self.sonics_dir,
            saving_dir=save_target,
            total_tracks=12,
            ratio_str="1 by 1",
            random_seed=42
        )

        self.assertEqual(result["total_requested"], 12)
        self.assertEqual(result["real_requested"], 6)
        self.assertEqual(result["fake_requested"], 6)

        self.assertTrue(os.path.exists(result["fake_csv_out"]))
        self.assertTrue(os.path.exists(result["real_csv_out"]))
        self.assertTrue(os.path.exists(result["dst_fake_dir"]))
        self.assertTrue(os.path.exists(result["dst_real_dir"]))

    def test_05_audio_perturbation(self):
        save_target = os.path.join(self.test_output_dir, "clean_dataset_pert")
        result = select_and_export_subset(
            sonics_dir=self.sonics_dir,
            saving_dir=save_target,
            total_tracks=2,
            ratio_str="1 by 1",
            random_seed=42
        )

        perturbations = {
            "resampling": "48 kHz",
            "lossy_codec": "MP3 128 kbps",
            "pitch": "+1 semitone",
            "tempo": "+5%",
            "butterworth_8khz": True,
            "normalize_14lufs": True
        }

        task = result["tasks"][0]
        inp_path, out_path, category = task
        process_single_audio_file(inp_path, out_path, perturbations)

        expected_mp3 = os.path.splitext(out_path)[0] + ".mp3"
        self.assertTrue(os.path.exists(expected_mp3))
        self.assertGreater(os.path.getsize(expected_mp3), 0)


if __name__ == "__main__":
    unittest.main()
