"""Estimate one table tennis stroke from time-stamped MediaPipe landmarks.

Distances use a torso scale in the camera plane. The wrist speed peak is
a movement landmark for segmentation and does not identify ball contact.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from os import PathLike
from typing import Literal

import numpy as np

from pose_landmarks import VideoPose, read_video_pose

Hand = Literal["left", "right"]
Quality = Literal["estimated", "low"]
PHASE_NAMES = (
    "Preparation",
    "Backswing",
    "Forward swing",
    "Follow-through",
    "Recovery",
)
# MediaPipe landmark indices, ordered left then right.
SHOULDERS = (11, 12)
ELBOWS = (13, 14)
WRISTS = (15, 16)
HIPS = (23, 24)

MIN_FRAMES = 12
MIN_VISIBILITY = 0.5
MAX_INTERPOLATION_SECONDS = 0.12
MIN_STEADY_SECONDS = 0.08
SMOOTHING_SECONDS = 0.025


@dataclass(frozen=True)
class MovementMetrics:
    wrist_travel_body_lengths: float
    wrist_displacement_body_lengths: float
    peak_wrist_speed_body_lengths_per_second: float
    peak_wrist_acceleration_body_lengths_per_second_squared: float
    elbow_angle_range_degrees: float | None
    shoulder_angle_range_degrees: float | None
    shoulder_travel_body_lengths: float
    torso_travel_body_lengths: float


@dataclass(frozen=True)
class StrokePhase:
    name: str
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    metrics: MovementMetrics


@dataclass(frozen=True)
class StrokeTimingResult:
    dominant_hand: Hand
    quality: Quality
    landmark_coverage: float | None
    warnings: tuple[str, ...]
    phases: tuple[StrokePhase, ...] = ()
    start_seconds: float | None = None
    end_seconds: float | None = None
    duration_seconds: float | None = None
    metrics: MovementMetrics | None = None


@dataclass(frozen=True)
class _Motion:
    times: np.ndarray
    wrist: np.ndarray
    velocity: np.ndarray
    speed: np.ndarray
    acceleration: np.ndarray
    elbow_angle: np.ndarray
    shoulder_angle: np.ndarray
    shoulder: np.ndarray
    torso: np.ndarray

    def metrics(self, first: int, last: int) -> MovementMetrics:
        span = slice(first, last + 1)
        return MovementMetrics(
            wrist_travel_body_lengths=_path_length(self.wrist[span]),
            wrist_displacement_body_lengths=float(
                np.linalg.norm(self.wrist[last] - self.wrist[first])
            ),
            peak_wrist_speed_body_lengths_per_second=float(self.speed[span].max()),
            peak_wrist_acceleration_body_lengths_per_second_squared=float(
                self.acceleration[span].max()
            ),
            elbow_angle_range_degrees=_angle_range(self.elbow_angle[span]),
            shoulder_angle_range_degrees=_angle_range(self.shoulder_angle[span]),
            shoulder_travel_body_lengths=_path_length(self.shoulder[span]),
            torso_travel_body_lengths=_path_length(self.torso[span]),
        )


def analyze_stroke_video(
    video_path: str | PathLike[str], *, dominant_hand: Hand = "right"
) -> StrokeTimingResult:
    """Decode a single-stroke clip with the posture classifier's pose reader."""
    return analyze_stroke_pose(read_video_pose(video_path), dominant_hand=dominant_hand)


def analyze_stroke_pose(
    video: VideoPose, *, dominant_hand: Hand = "right"
) -> StrokeTimingResult:
    """Analyse a decoded clip while retaining its timing and image metadata."""
    observed_times = np.asarray(video.timestamps)
    return analyze_stroke_timing(
        video.landmarks,
        fps=video.fps,
        timestamps=observed_times
        if _valid_timestamps(observed_times, len(video.landmarks))
        else None,
        dominant_hand=dominant_hand,
        image_size=video.image_size,
    )


def analyze_stroke_timing(
    landmarks: Sequence[np.ndarray | None],
    *,
    fps: float,
    timestamps: Sequence[float] | None = None,
    dominant_hand: Hand = "right",
    image_size: tuple[int, int] | None = None,
) -> StrokeTimingResult:
    """Analyse 33-by-4 MediaPipe frames, using times in seconds when supplied.

    A low-quality result has no invented phase boundaries. Landmark coverage
    is the observed fraction of the clip before any brief gap is interpolated.
    The projection assumes a fixed camera. Image size corrects for aspect ratio
    and may be omitted when coordinates are already in an equal-axis space.
    """
    if dominant_hand not in ("left", "right"):
        raise ValueError("dominant_hand must be 'left' or 'right'")
    count = len(landmarks)
    if count < MIN_FRAMES:
        return StrokeTimingResult(
            dominant_hand,
            "low",
            None,
            ("Too few video frames to estimate all five phases.",),
        )

    warnings = []
    if timestamps is None:
        if not np.isfinite(fps) or fps <= 0:
            return StrokeTimingResult(
                dominant_hand,
                "low",
                None,
                ("No usable video timestamps or frame rate.",),
            )
        times = np.arange(count) / fps
        warnings.append(
            "Per-frame timestamps were unavailable. Timing uses the video frame rate."
        )
    else:
        times = np.asarray(timestamps, dtype=float)
        if not _valid_timestamps(times, count):
            return StrokeTimingResult(
                dominant_hand,
                "low",
                None,
                ("Video timestamps must be finite and strictly increasing.",),
            )

    side = int(dominant_hand == "right")
    positions = _visible_positions(landmarks, side, image_size)
    observed = np.isfinite(positions).all(axis=(1, 2))
    coverage = float(observed.mean())
    _fill_short_gaps(positions, times, observed)
    usable = np.isfinite(positions).all(axis=(1, 2))

    if not observed.all():
        warnings.append("Some required landmarks were missing, hidden, or unusable.")
    if np.any(usable & ~observed):
        warnings.append("Brief landmark gaps were interpolated.")
    if usable.sum() < MIN_FRAMES:
        warnings.append("Too few usable pose frames to identify a complete stroke.")
        return StrokeTimingResult(dominant_hand, "low", coverage, tuple(warnings))

    # Check for decoder timestamp gaps as well as missing landmark runs.
    max_interval = max(
        MAX_INTERPOLATION_SECONDS, 2.5 * float(np.median(np.diff(times)))
    )
    detection = None
    for run_start, run_end in _runs(usable):
        cuts = (
            np.flatnonzero(np.diff(times[run_start:run_end]) > max_interval)
            + run_start
            + 1
        )
        edges = (run_start, *cuts, run_end)
        for first, stop in pairwise(edges):
            if stop - first < MIN_FRAMES:
                continue
            motion = _calculate_motion(times[first:stop], positions[first:stop], side)
            for boundaries in _stroke_candidates(motion):
                start, end = first + boundaries[0], first + boundaries[-1]
                if observed[start : end + 1].mean() < 0.7:
                    continue
                if detection is not None:
                    warnings.append(
                        "More than one plausible stroke was found. Use a single-stroke clip."
                    )
                    return StrokeTimingResult(
                        dominant_hand, "low", coverage, tuple(warnings)
                    )
                detection = motion, boundaries

    if detection is None:
        warnings.append(
            "No clear complete stroke with a visible preparation and recovery was found."
        )
        return StrokeTimingResult(dominant_hand, "low", coverage, tuple(warnings))

    motion, boundaries = detection
    phases = []
    for name, first, last in zip(PHASE_NAMES, boundaries, boundaries[1:]):
        start = float(motion.times[first])
        end = float(motion.times[last])
        phases.append(
            StrokePhase(name, start, end, end - start, motion.metrics(first, last))
        )
    start = phases[0].start_seconds
    end = phases[-1].end_seconds
    return StrokeTimingResult(
        dominant_hand,
        "estimated",
        coverage,
        tuple(warnings),
        tuple(phases),
        start,
        end,
        end - start,
        motion.metrics(boundaries[0], boundaries[-1]),
    )


def _valid_timestamps(times: np.ndarray, count: int) -> bool:
    return (
        count >= 2
        and times.shape == (count,)
        and bool(np.isfinite(times).all())
        and times[0] >= 0
        and bool(np.all(np.diff(times) > 0))
    )


def _visible_positions(
    landmarks: Sequence[np.ndarray | None],
    side: int,
    image_size: tuple[int, int] | None,
) -> np.ndarray:
    indices = [*SHOULDERS, *HIPS, ELBOWS[side], WRISTS[side]]
    positions = np.full((len(landmarks), len(indices), 2), np.nan)
    # MediaPipe x and y are relative to separate image dimensions.
    aspect = 1.0
    if image_size is not None:
        width, height = image_size
        if width <= 0 or height <= 0:
            raise ValueError("image_size must contain a positive width and height")
        aspect = width / height
    for index, frame in enumerate(landmarks):
        if frame is None or np.shape(frame) != (33, 4):
            continue
        selected = np.asarray(frame)[indices]
        if not np.isfinite(selected[:, [0, 1, 3]]).all() or np.any(
            selected[:, 3] < MIN_VISIBILITY
        ):
            continue
        points = selected[:, :2] * [aspect, 1.0]
        shoulder_width = np.linalg.norm(points[0] - points[1])
        torso_length = np.linalg.norm(
            points[:2].mean(axis=0) - points[2:4].mean(axis=0)
        )
        if max(shoulder_width, torso_length) > 1e-6:
            positions[index] = points
    return positions


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return list(zip(edges[::2], edges[1::2]))


def _fill_short_gaps(
    positions: np.ndarray, times: np.ndarray, observed: np.ndarray
) -> None:
    for first, stop in _runs(~observed):
        if first == 0 or stop == len(times):
            continue
        span = times[stop] - times[first - 1]
        if span <= MAX_INTERPOLATION_SECONDS:
            fraction = (times[first:stop] - times[first - 1])[:, None, None] / span
            positions[first:stop] = positions[first - 1] + fraction * (
                positions[stop] - positions[first - 1]
            )


def _smooth_positions(times: np.ndarray, positions: np.ndarray) -> np.ndarray:
    radius = 3 * SMOOTHING_SECONDS
    first_indices = np.searchsorted(times, times - radius)
    end_indices = np.searchsorted(times, times + radius, side="right")
    smoothed = np.empty_like(positions)
    for index, (first, end) in enumerate(zip(first_indices, end_indices)):
        offsets = (times[first:end] - times[index]) / SMOOTHING_SECONDS
        weights = np.exp(-0.5 * offsets**2)
        smoothed[index] = np.average(positions[first:end], axis=0, weights=weights)
    return smoothed


def _calculate_motion(times: np.ndarray, positions: np.ndarray, side: int) -> _Motion:
    shoulders = positions[:, :2].mean(axis=1)
    hips = positions[:, 2:4].mean(axis=1)
    scale = np.median(
        np.maximum(
            np.linalg.norm(positions[:, 0] - positions[:, 1], axis=1),
            np.linalg.norm(shoulders - hips, axis=1),
        )
    )
    points = _smooth_positions(times, positions) / scale
    shoulder, hip = points[:, side], points[:, 2 + side]
    elbow, wrist = points[:, 4], points[:, 5]
    shoulder_center = points[:, :2].mean(axis=1)
    hip_center = points[:, 2:4].mean(axis=1)
    wrist_relative = wrist - shoulder_center
    velocity = np.gradient(wrist_relative, times, axis=0)
    return _Motion(
        times,
        wrist_relative,
        velocity,
        np.linalg.norm(velocity, axis=1),
        np.linalg.norm(np.gradient(velocity, times, axis=0), axis=1),
        _joint_angle(shoulder - elbow, wrist - elbow),
        _joint_angle(elbow - shoulder, hip - shoulder),
        shoulder - hip_center,
        (shoulder_center + hip_center) / 2,
    )


def _joint_angle(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    lengths = np.linalg.norm(first, axis=1) * np.linalg.norm(second, axis=1)
    cosine = np.full(len(first), np.nan)
    np.divide(np.sum(first * second, axis=1), lengths, out=cosine, where=lengths > 1e-8)
    return np.degrees(np.arccos(np.clip(cosine, -1, 1)))


def _angle_range(angles: np.ndarray) -> float | None:
    present = angles[np.isfinite(angles)]
    return float(np.ptp(present)) if len(present) >= 2 else None


def _path_length(points: np.ndarray) -> float:
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())


def _stroke_candidates(motion: _Motion) -> list[tuple[int, ...]]:
    speed = motion.speed
    # A single very fast movement should not define the quiet threshold.
    baseline, active_speed = np.quantile(speed, [0.2, 0.9])
    quiet_limit = max(0.12, min(3 * baseline, 0.1 * active_speed), 0.07 * active_speed)
    steady = [
        (first, stop - 1)
        for first, stop in _runs(speed <= quiet_limit)
        if motion.times[stop - 1] - motion.times[first] >= MIN_STEADY_SECONDS
    ]
    if len(steady) < 2:
        return []

    peaks = np.flatnonzero((speed[1:-1] >= speed[:-2]) & (speed[1:-1] > speed[2:])) + 1
    # Look for slower strokes too. Each candidate must supply its own reversals,
    # steady preparation, and recovery before it can count as a complete stroke.
    peaks = peaks[speed[peaks] >= max(1.0, 2 * quiet_limit)]
    candidates = []
    for peak in sorted(peaks, key=lambda index: speed[index], reverse=True):
        if any(bounds[1] <= peak <= bounds[-1] for bounds in candidates):
            continue
        candidate = _phase_boundaries(motion, int(peak), steady, quiet_limit)
        if candidate is not None and not any(
            candidate[1] < bounds[-1] and bounds[1] < candidate[-1]
            for bounds in candidates
        ):
            candidates.append(candidate)
    return candidates


def _phase_boundaries(
    motion: _Motion, peak: int, steady: list[tuple[int, int]], quiet_limit: float
) -> tuple[int, ...] | None:
    direction = motion.velocity[peak] / motion.speed[peak]
    projected_position = motion.wrist @ direction
    projected_speed = motion.velocity @ direction
    reversal_limit = max(quiet_limit, 0.12 * motion.speed[peak])
    retreat = np.flatnonzero(projected_speed < -reversal_limit)
    before = retreat[retreat < peak]
    after = retreat[retreat > peak]
    if not len(before) or not len(after):
        return None

    back_motion, return_motion = before[-1], after[0]
    forward_start = back_motion + int(np.argmin(projected_position[back_motion:peak]))
    recovery_start = peak + int(np.argmax(projected_position[peak : return_motion + 1]))
    preparation = next((run for run in reversed(steady) if run[1] < back_motion), None)
    recovery = next((run for run in steady if run[0] > return_motion), None)
    if preparation is None or recovery is None:
        return None

    start, backswing_start = preparation
    end = recovery[0]
    bounds = (start, backswing_start, forward_start, peak, recovery_start, end)
    if any(left >= right for left, right in pairwise(bounds)):
        return None

    forward = projected_position[recovery_start] - projected_position[forward_start]
    backswing = projected_position[backswing_start] - projected_position[forward_start]
    returned = projected_position[recovery_start] - projected_position[end]
    ready_distance = np.linalg.norm(motion.wrist[end] - motion.wrist[backswing_start])
    if forward < 0.3 or min(backswing, returned) < max(0.1, 0.18 * forward):
        return None
    if ready_distance > 0.65 * forward:
        return None

    active = slice(backswing_start, recovery_start + 1)
    elbow_change = _angle_range(motion.elbow_angle[active]) or 0.0
    shoulder_change = _angle_range(motion.shoulder_angle[active]) or 0.0
    if max(elbow_change, shoulder_change) < 8:
        return None
    return bounds
