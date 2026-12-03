"""Deterministic tests using synthetic pose frames rather than labeled videos."""

import json
import math
import unittest
from dataclasses import asdict
from itertools import pairwise
from unittest.mock import patch

import numpy as np

from pose_landmarks import VideoPose
from stroke_timing import analyze_stroke_timing, analyze_stroke_video

FPS = 60
FRAME_TIMES = np.arange(2 * FPS + FPS // 5 + 1) / FPS
EXPECTED_PHASES = [
    "Preparation",
    "Backswing",
    "Forward swing",
    "Follow-through",
    "Recovery",
]


def synthetic_stroke(times=FRAME_TIMES, hand="right", wrist_x=None):
    frames = np.zeros((len(times), 33, 4))
    frames[:, :, 3] = 1
    for index, coordinates in {
        11: (0.40, 0.35),
        12: (0.60, 0.35),
        13: (0.37, 0.47),
        14: (0.63, 0.47),
        15: (0.36, 0.58),
        16: (0.64, 0.58),
        23: (0.43, 0.64),
        24: (0.57, 0.64),
    }.items():
        frames[:, index, :2] = coordinates

    if wrist_x is None:
        wrist_x = np.full(len(times), 0.64)
        for start, end, initial, final in (
            (0.30, 0.76, 0.64, 0.44),
            (0.76, 1.12, 0.44, 0.91),
            (1.12, 1.76, 0.91, 0.64),
        ):
            segment = (times >= start) & (times < end)
            fraction = (times[segment] - start) / (end - start)
            wrist_x[segment] = initial + (final - initial) * (
                3 * fraction**2 - 2 * fraction**3
            )

    elbow_x = 0.63 + 0.25 * (wrist_x - 0.64)
    if hand == "right":
        frames[:, 14, 0] = elbow_x
        frames[:, 16, 0] = wrist_x
    else:
        frames[:, 13, 0] = 1 - elbow_x
        frames[:, 15, 0] = 1 - wrist_x
    return frames


class StrokeTimingTests(unittest.TestCase):
    def analyze(self, frames, **kwargs):
        options = {"fps": FPS, "image_size": (640, 640)}
        return analyze_stroke_timing(frames, **{**options, **kwargs})

    def assert_low(self, result):
        self.assertEqual(result.quality, "low")
        self.assertEqual(result.phases, ())
        self.assertIsNone(result.start_seconds)
        self.assertIsNone(result.duration_seconds)
        self.assertTrue(result.warnings)

    def test_recovers_all_phases_from_a_synthetic_stroke(self):
        result = self.analyze(synthetic_stroke(), timestamps=FRAME_TIMES)
        self.assertEqual(result.quality, "estimated", result.warnings)
        self.assertEqual([phase.name for phase in result.phases], EXPECTED_PHASES)
        boundaries = [phase.start_seconds for phase in result.phases] + [
            result.end_seconds
        ]
        for actual, expected in zip(boundaries, [0, 0.30, 0.76, 0.94, 1.12, 1.76]):
            self.assertAlmostEqual(actual, expected, delta=0.12)
        forward = result.phases[2].metrics
        self.assertGreater(forward.peak_wrist_speed_body_lengths_per_second, 2)
        self.assertGreater(
            forward.peak_wrist_acceleration_body_lengths_per_second_squared, 0
        )
        self.assertGreater(result.metrics.elbow_angle_range_degrees, 10)
        self.assertGreater(result.metrics.shoulder_angle_range_degrees, 10)
        self.assertGreater(forward.wrist_travel_body_lengths, 0.4)
        self.assertAlmostEqual(result.metrics.torso_travel_body_lengths, 0)
        json.dumps(asdict(result), allow_nan=False)

    def test_uses_exact_irregular_timestamps_and_keeps_durations_consistent(self):
        elapsed = np.cumsum(np.resize([0.012, 0.023, 0.015, 0.020], len(FRAME_TIMES)))
        elapsed -= elapsed[0]
        timestamps = 7 + elapsed
        result = self.analyze(synthetic_stroke(elapsed), fps=145, timestamps=timestamps)
        self.assertEqual(result.quality, "estimated", result.warnings)
        self.assertGreaterEqual(result.start_seconds, 7)
        self.assertLess(result.end_seconds, 9)
        for phase in result.phases:
            self.assertIn(phase.start_seconds, timestamps)
            self.assertIn(phase.end_seconds, timestamps)
            self.assertGreater(phase.duration_seconds, 0)
        for first, second in pairwise(result.phases):
            self.assertEqual(first.end_seconds, second.start_seconds)
        self.assertTrue(
            math.isclose(
                math.fsum(phase.duration_seconds for phase in result.phases),
                result.duration_seconds,
            )
        )

    def test_interpolates_a_brief_missing_landmark_gap(self):
        frames = list(synthetic_stroke())
        frames[54:57] = [None] * 3
        result = self.analyze(frames, timestamps=FRAME_TIMES)
        self.assertEqual(result.quality, "estimated", result.warnings)
        self.assertLess(result.landmark_coverage, 1)
        self.assertTrue(any("interpolated" in warning for warning in result.warnings))

    def test_does_not_bridge_a_long_missing_landmark_gap(self):
        frames = list(synthetic_stroke())
        frames[46:68] = [None] * 22
        result = self.analyze(frames, timestamps=FRAME_TIMES)
        self.assert_low(result)
        self.assertFalse(any("interpolated" in warning for warning in result.warnings))

    def test_does_not_bridge_a_gap_in_video_timestamps(self):
        timestamps = FRAME_TIMES.copy()
        timestamps[55:] += 1
        self.assert_low(self.analyze(synthetic_stroke(), timestamps=timestamps))

    def test_no_landmarks_returns_low_quality(self):
        self.assert_low(self.analyze([None] * len(FRAME_TIMES)))

    def test_low_visibility_returns_low_quality(self):
        frames = synthetic_stroke()
        frames[:, 16, 3] = 0.15
        result = self.analyze(frames)
        self.assert_low(result)
        self.assertEqual(result.landmark_coverage, 0)

    def test_short_sequence_returns_low_quality(self):
        self.assert_low(self.analyze(synthetic_stroke()[:8]))

    def test_invalid_frame_rate_without_timestamps_returns_low_quality(self):
        for fps in (0, -30, math.nan, math.inf):
            with self.subTest(fps=fps):
                self.assert_low(self.analyze(synthetic_stroke(), fps=fps))

    def test_good_timestamps_work_when_fps_metadata_is_invalid(self):
        result = self.analyze(synthetic_stroke(), fps=math.nan, timestamps=FRAME_TIMES)
        self.assertEqual(result.quality, "estimated", result.warnings)

    def test_frame_rate_fallback_preserves_stroke_timing_at_twenty_four_fps(self):
        times = np.arange(54) / 24
        result = self.analyze(synthetic_stroke(times), fps=24)
        self.assertEqual(result.quality, "estimated", result.warnings)
        self.assertAlmostEqual(result.phases[2].start_seconds, 0.76, delta=0.10)
        self.assertAlmostEqual(result.end_seconds, 1.76, delta=0.15)

    def test_invalid_explicit_timestamps_return_low_quality(self):
        duplicate = FRAME_TIMES.copy()
        duplicate[26] = duplicate[25]
        for timestamps in (duplicate, FRAME_TIMES[:-1], FRAME_TIMES[::-1]):
            with self.subTest(timestamps=timestamps[:3]):
                self.assert_low(self.analyze(synthetic_stroke(), timestamps=timestamps))

    def test_stationary_player_returns_low_quality(self):
        stationary = np.repeat(synthetic_stroke()[:1], len(FRAME_TIMES), axis=0)
        self.assert_low(self.analyze(stationary))

    def test_motion_without_stroke_reversals_returns_low_quality(self):
        movement = np.clip((FRAME_TIMES - 0.35) / 1.0, 0, 1) * 0.55
        frames = synthetic_stroke(wrist_x=0.25 + movement)
        self.assert_low(self.analyze(frames))

    def test_stroke_cut_off_before_recovery_returns_low_quality(self):
        self.assert_low(self.analyze(synthetic_stroke()[:82]))

    def test_multiple_clear_strokes_are_reported_as_ambiguous(self):
        repeated = np.concatenate([synthetic_stroke(), synthetic_stroke()])
        result = self.analyze(repeated)
        self.assert_low(result)
        self.assertTrue(any("More than one" in warning for warning in result.warnings))

    def test_two_valid_strokes_at_different_speeds_are_ambiguous(self):
        normal = synthetic_stroke()
        slow_times = np.arange(2 * len(FRAME_TIMES)) / (2 * FPS)
        slow = synthetic_stroke(slow_times)
        self.assertEqual(self.analyze(slow).quality, "estimated")
        for first, second in ((normal, slow), (slow, normal)):
            result = self.analyze(np.concatenate((first, second)))
            self.assert_low(result)
            self.assertTrue(
                any("More than one" in warning for warning in result.warnings)
            )

    def test_smoothing_limits_frame_to_frame_jitter(self):
        reference = self.analyze(synthetic_stroke(), timestamps=FRAME_TIMES)
        frames = synthetic_stroke()
        frames[:, 16, 0] += np.where(np.arange(len(frames)) % 2, 0.008, -0.008)
        noisy = self.analyze(frames, timestamps=FRAME_TIMES)
        self.assertEqual(noisy.quality, "estimated", noisy.warnings)
        for actual, expected in zip(noisy.phases, reference.phases):
            self.assertAlmostEqual(
                actual.start_seconds, expected.start_seconds, delta=0.04
            )
        self.assertAlmostEqual(
            noisy.metrics.peak_wrist_speed_body_lengths_per_second,
            reference.metrics.peak_wrist_speed_body_lengths_per_second,
            delta=0.25,
        )

    def test_aspect_ratio_correction_preserves_mirrored_stroke_measurements(self):
        for hand in ("right", "left"):
            with self.subTest(hand=hand):
                points = synthetic_stroke(hand=hand)
                square = self.analyze(
                    points, dominant_hand=hand, timestamps=FRAME_TIMES
                )
                points[:, :, 0] *= 9 / 16
                wide = self.analyze(
                    points,
                    dominant_hand=hand,
                    timestamps=FRAME_TIMES,
                    image_size=(1280, 720),
                )
                self.assertEqual(wide.quality, "estimated", wide.warnings)
                self.assertEqual(
                    [phase.start_seconds for phase in wide.phases],
                    [phase.start_seconds for phase in square.phases],
                )
                self.assertAlmostEqual(
                    wide.metrics.peak_wrist_speed_body_lengths_per_second,
                    square.metrics.peak_wrist_speed_body_lengths_per_second,
                )

    def test_left_and_right_hands_use_the_selected_arm(self):
        for hand, other_wrist in (("left", 16), ("right", 15)):
            with self.subTest(hand=hand):
                frames = synthetic_stroke(hand=hand)
                frames[:, other_wrist, 3] = 0
                result = self.analyze(frames, dominant_hand=hand)
                self.assertEqual(result.quality, "estimated", result.warnings)
                self.assertEqual(result.dominant_hand, hand)
                other_hand = "right" if hand == "left" else "left"
                self.assert_low(self.analyze(frames, dominant_hand=other_hand))
        with self.assertRaisesRegex(ValueError, "dominant_hand"):
            self.analyze(synthetic_stroke(), dominant_hand="both")

    def test_normalization_preserves_timing_and_speed_under_uniform_rescaling(self):
        frames = synthetic_stroke()
        original = self.analyze(frames)
        frames[:, :, :2] = 0.55 * frames[:, :, :2] + [0.15, 0.10]
        scaled = self.analyze(frames)
        self.assertEqual(scaled.quality, "estimated", scaled.warnings)
        self.assertAlmostEqual(scaled.duration_seconds, original.duration_seconds)
        self.assertAlmostEqual(
            scaled.metrics.peak_wrist_speed_body_lengths_per_second,
            original.metrics.peak_wrist_speed_body_lengths_per_second,
        )

    def test_video_adapter_reuses_shared_pose_reader_and_falls_back_to_fps(self):
        video = VideoPose(
            tuple(synthetic_stroke()), (0.0,) * len(FRAME_TIMES), FPS, (640, 640)
        )
        with patch("stroke_timing.read_video_pose", return_value=video) as reader:
            result = analyze_stroke_video("input.mp4")
        reader.assert_called_once_with("input.mp4")
        self.assertEqual(result.quality, "estimated", result.warnings)
        self.assertTrue(any("frame rate" in warning for warning in result.warnings))
