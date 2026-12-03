"""Upload and analysis endpoint for the Stroke Timing Analyzer."""

from dataclasses import asdict
from io import SEEK_END
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from pose_landmarks import read_video_pose
from stroke_timing import analyze_stroke_pose

MAX_VIDEO_BYTES = 50_000_000
MAX_VIDEO_FRAMES = 3_600
MULTIPART_ALLOWANCE_BYTES = 1024 * 1024
VIDEO_SUFFIXES = {".mp4", ".mov", ".webm", ".avi"}

stroke_timing_bp = Blueprint("stroke_timing", __name__, url_prefix="/stroke-timing")


def _matches_video_container(suffix: str, header: bytes) -> bool:
    if suffix in {".mp4", ".mov"}:
        return header[4:8] in {b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip"}
    if suffix == ".webm":
        return header.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in header
    return header.startswith(b"RIFF") and header[8:12] == b"AVI "


@stroke_timing_bp.post("/analyze")
def analyze_stroke_upload():
    # Apply the upload limit to this endpoint only, before parsing multipart data.
    request_limit = MAX_VIDEO_BYTES + MULTIPART_ALLOWANCE_BYTES
    if request.max_content_length is None or request.max_content_length > request_limit:
        request.max_content_length = request_limit

    try:
        video = request.files.get("video")
        dominant_hand = request.form.get("dominant_hand", "right")
        if video is None or not video.filename:
            return jsonify(success=False, error="Choose a video to analyze."), 400
        if dominant_hand not in {"left", "right"}:
            return jsonify(
                success=False, error="Choose left or right as the dominant hand."
            ), 400

        suffix = Path(video.filename).suffix.lower()
        if suffix not in VIDEO_SUFFIXES:
            return jsonify(
                success=False, error="Upload an MP4, MOV, WebM, or AVI video."
            ), 415

        size = video.stream.seek(0, SEEK_END)
        if size > MAX_VIDEO_BYTES:
            raise RequestEntityTooLarge()
        if size == 0:
            return jsonify(success=False, error="The uploaded video is empty."), 400

        video.stream.seek(0)
        header = video.stream.read(128)
        if not _matches_video_container(suffix, header):
            return jsonify(
                success=False, error="The file contents do not match its video format."
            ), 415
        video.stream.seek(0)

        with TemporaryDirectory(prefix="tt-stroke-") as directory:
            path = Path(directory) / f"clip{suffix}"
            video.save(path)
            pose = read_video_pose(path, frame_limit=MAX_VIDEO_FRAMES + 1)
            if len(pose.landmarks) > MAX_VIDEO_FRAMES:
                return jsonify(
                    success=False,
                    error="The video contains more than 3,600 frames. Trim it to one stroke and try again.",
                ), 422
            if len(pose.landmarks) < 2:
                return jsonify(
                    success=False,
                    error="The video could not be read as a multi-frame clip. Try exporting it as MP4.",
                ), 422
            result = analyze_stroke_pose(pose, dominant_hand=dominant_hand)

        return jsonify(success=True, data=asdict(result))
    except RequestEntityTooLarge:
        return jsonify(success=False, error="Choose a video of 50 MB or smaller."), 413
    except Exception:
        current_app.logger.exception("Stroke timing analysis failed")
        return jsonify(
            success=False, error="The video could not be analyzed. Please try again."
        ), 500
