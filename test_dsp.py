import io
import json
import subprocess
import sys
import unittest
import wave

import numpy as np

from dsp import DEMO_RATE, example, kernel, process, wave_bytes


class DSPTests(unittest.TestCase):
    def test_lowpass_kernel_is_symmetric_and_preserves_dc(self):
        coefficients = kernel(DEMO_RATE, 700, 63)
        np.testing.assert_allclose(coefficients, coefficients[::-1])
        self.assertAlmostEqual(coefficients.sum(), 1)

    def test_valid_cutoff_recovers_reference_more_than_overfiltering(self):
        reference, measured = example()
        good, result = process(reference, measured, DEMO_RATE, 700, 63)
        low, _ = process(reference, measured, DEMO_RATE, 120, 63)
        self.assertEqual(len(result), len(reference))
        self.assertEqual(good["samplesCompared"], 15938)
        self.assertGreater(good["after"]["snrDb"], good["before"]["snrDb"] + 8)
        self.assertLess(good["after"]["rmse"], low["after"]["rmse"])

    def test_wav_contains_the_expected_rate_and_sample_count(self):
        clean, noisy = example()
        _, output = process(clean, noisy, DEMO_RATE, 700, 63)
        with wave.open(io.BytesIO(wave_bytes(output, DEMO_RATE, 1.4))) as recording:
            self.assertEqual((recording.getframerate(), recording.getnframes(), recording.getsampwidth()), (8000, 16000, 2))

    def test_rejects_invalid_input(self):
        with self.assertRaises(ValueError):
            kernel(8000, 4000, 63)
        with self.assertRaises(ValueError):
            process([0] * 200, [float("nan")] * 200, 8000, 700, 63)

    def test_cli_returns_the_same_reproducible_metrics(self):
        raw = subprocess.check_output([sys.executable, "app.py", "demo"], text=True, timeout=15)
        clean, noisy = example()
        report, _ = process(clean, noisy, DEMO_RATE, 700, 63)
        self.assertEqual(json.loads(raw)["after"], report["after"])
