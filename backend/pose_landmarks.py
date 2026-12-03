"""Shared MediaPipe landmark reader for uploaded videos."""

from dataclasses import dataclass
from os import PathLike

import numpy as np


@dataclass(frozen=True)
class VideoPose:
    landmarks: tuple[np.ndarray | None, ...]
    timestamps: tuple[float, ...]
    fps: float
    image_size: tuple[int, int] | None


def read_video_pose(
    video_path: str | PathLike[str], *, frame_limit: int | None = None
) -> VideoPose:
    """Read x, y, z and visibility in MediaPipe's 33-landmark order."""
    import cv2
    import mediapipe as mp

    landmarks = []
    timestamps = []
    image_size = None
    with mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1) as pose:
        capture = cv2.VideoCapture(str(video_path))
        try:
            fps = capture.get(cv2.CAP_PROP_FPS)
            while frame_limit is None or len(landmarks) < frame_limit:
                ok, frame = capture.read()
                if not ok:
                    break

                if image_size is None:
                    height, width = frame.shape[:2]
                    image_size = (width, height)
                timestamps.append(capture.get(cv2.CAP_PROP_POS_MSEC) / 1000)
                result = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                points = result.pose_landmarks
                landmarks.append(
                    np.array(
                        [[lm.x, lm.y, lm.z, lm.visibility] for lm in points.landmark]
                    )
                    if points
                    else None
                )
        finally:
            capture.release()

    return VideoPose(tuple(landmarks), tuple(timestamps), fps, image_size)
