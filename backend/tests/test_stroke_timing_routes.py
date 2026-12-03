"""Tests for the stroke upload contract, independent of the coaching services."""

import math
import unittest
from io import BytesIO
from unittest.mock import patch

from flask import Flask
from flask_cors import CORS
from test_stroke_timing import EXPECTED_PHASES, FPS, FRAME_TIMES, synthetic_stroke

from pose_landmarks import VideoPose
from stroke_timing_routes import MAX_VIDEO_FRAMES, stroke_timing_bp

MP4_HEADER = b"\x00\x00\x00\x18ftypisom"
ENDPOINT = "/stroke-timing/analyze"


class StrokeTimingUploadTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        CORS(self.app)
        self.app.register_blueprint(stroke_timing_bp)
        self.client = self.app.test_client()

    def upload(self, video=MP4_HEADER, filename="stroke.mp4", **settings):
        return self.client.post(
            ENDPOINT,
            data={"video": (BytesIO(video), filename), **settings},
            content_type="multipart/form-data",
        )

    def assert_api_error(self, response, status, message):
        self.assertEqual(response.status_code, status)
        body = response.get_json()
        self.assertEqual(body, {"success": False, "error": message})

    def test_valid_upload_returns_phase_details_and_removes_the_file(self):
        times = tuple(FRAME_TIMES)
        frames = tuple(synthetic_stroke(hand="left"))
        paths = []

        def read_fixture(path, *, frame_limit):
            paths.append(path)
            self.assertEqual(frame_limit, MAX_VIDEO_FRAMES + 1)
            self.assertEqual(path.name, "clip.mp4")
            self.assertEqual(path.read_bytes(), MP4_HEADER)
            return VideoPose(frames, times, FPS, (640, 640))

        with patch("stroke_timing_routes.read_video_pose", side_effect=read_fixture):
            response = self.upload(filename="example.MP4", dominant_hand="left")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(paths), 1)
        self.assertFalse(paths[0].parent.exists())
        self.assertTrue(response.get_json()["success"])
        result = response.get_json()["data"]
        self.assertEqual(result["dominant_hand"], "left")
        self.assertEqual(result["quality"], "estimated")
        self.assertEqual(result["warnings"], [])
        phases = result["phases"]
        self.assertEqual([phase["name"] for phase in phases], EXPECTED_PHASES)
        self.assertEqual(result["start_seconds"], phases[0]["start_seconds"])
        self.assertEqual(result["end_seconds"], phases[-1]["end_seconds"])
        self.assertTrue(
            math.isclose(
                result["duration_seconds"],
                math.fsum(phase["duration_seconds"] for phase in phases),
            )
        )
        self.assertGreater(
            result["metrics"]["peak_wrist_speed_body_lengths_per_second"], 0
        )
        self.assertGreater(result["metrics"]["elbow_angle_range_degrees"], 0)
        self.assertGreater(phases[2]["metrics"]["shoulder_angle_range_degrees"], 0)

    def test_readable_video_without_landmarks_reports_low_quality(self):
        pose = VideoPose(
            (None,) * len(FRAME_TIMES), tuple(FRAME_TIMES), FPS, (640, 640)
        )
        with patch("stroke_timing_routes.read_video_pose", return_value=pose):
            response = self.upload()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        result = response.get_json()["data"]
        self.assertEqual(result["dominant_hand"], "right")
        self.assertEqual(result["quality"], "low")
        self.assertEqual(result["phases"], [])
        self.assertIsNone(result["duration_seconds"])
        self.assertTrue(result["warnings"])

    def test_requires_video_and_rejects_empty_upload(self):
        self.assert_api_error(
            self.client.post(ENDPOINT), 400, "Choose a video to analyze."
        )
        self.assert_api_error(
            self.upload(video=b""), 400, "The uploaded video is empty."
        )

    def test_rejects_invalid_dominant_hand(self):
        with patch("stroke_timing_routes.read_video_pose") as reader:
            self.assert_api_error(
                self.upload(dominant_hand="both"),
                400,
                "Choose left or right as the dominant hand.",
            )
        reader.assert_not_called()

    def test_rejects_unsupported_type_and_wrong_container(self):
        with patch("stroke_timing_routes.read_video_pose") as reader:
            self.assert_api_error(
                self.upload(filename="stroke.txt"),
                415,
                "Upload an MP4, MOV, WebM, or AVI video.",
            )
            self.assert_api_error(
                self.upload(video=b"not-a-video"),
                415,
                "The file contents do not match its video format.",
            )
        reader.assert_not_called()

    def test_accepts_supported_containers(self):
        containers = {
            "clip.mp4": MP4_HEADER,
            "clip.mov": b"\x00\x00\x00\x10moov",
            "clip.webm": b"\x1a\x45\xdf\xa3\x9f\x42\x82\x84webm",
            "clip.avi": b"RIFF\x24\x00\x00\x00AVI ",
        }
        pose = VideoPose((None, None), (0.0, 0.03), FPS, (640, 640))
        with patch("stroke_timing_routes.read_video_pose", return_value=pose):
            for filename, header in containers.items():
                with self.subTest(filename=filename):
                    self.assertEqual(self.upload(header, filename).status_code, 200)

    def test_rejects_oversized_file_and_oversized_request(self):
        with (
            patch("stroke_timing_routes.MAX_VIDEO_BYTES", 128),
            patch("stroke_timing_routes.MULTIPART_ALLOWANCE_BYTES", 1024),
            patch("stroke_timing_routes.read_video_pose") as reader,
        ):
            for size in (129, 2000):
                with self.subTest(size=size):
                    self.assert_api_error(
                        self.upload(MP4_HEADER.ljust(size, b"\0")),
                        413,
                        "Choose a video of 50 MB or smaller.",
                    )
        reader.assert_not_called()
        self.assertIsNone(self.app.config["MAX_CONTENT_LENGTH"])

    def test_unreadable_container_returns_422_and_cleans_up(self):
        paths = []

        def read_unreadable(path, *, frame_limit):
            paths.append(path)
            self.assertTrue(path.is_file())
            return VideoPose((), (), 0, None)

        with patch("stroke_timing_routes.read_video_pose", side_effect=read_unreadable):
            self.assert_api_error(
                self.upload(),
                422,
                "The video could not be read as a multi-frame clip. Try exporting it as MP4.",
            )
        self.assertFalse(paths[0].parent.exists())

    def test_processing_error_is_generic_and_cleans_up(self):
        paths = []

        def fail_processing(path, *, frame_limit):
            paths.append(path)
            self.assertTrue(path.is_file())
            raise RuntimeError("private decoder detail")

        with (
            patch("stroke_timing_routes.read_video_pose", side_effect=fail_processing),
            self.assertLogs(self.app.logger, level="ERROR"),
        ):
            self.assert_api_error(
                self.upload(), 500, "The video could not be analyzed. Please try again."
            )
        self.assertFalse(paths[0].parent.exists())

    def test_rejects_clips_over_decoded_frame_limit_and_cleans_up(self):
        paths = []

        def read_long_clip(path, *, frame_limit):
            paths.append(path)
            self.assertEqual(frame_limit, MAX_VIDEO_FRAMES + 1)
            return VideoPose((None,) * frame_limit, (), FPS, (640, 640))

        with (
            patch("stroke_timing_routes.read_video_pose", side_effect=read_long_clip),
            patch("stroke_timing_routes.analyze_stroke_pose") as analyze,
        ):
            self.assert_api_error(
                self.upload(),
                422,
                "The video contains more than 3,600 frames. Trim it to one stroke and try again.",
            )
        analyze.assert_not_called()
        self.assertFalse(paths[0].parent.exists())

    def test_allows_frontend_cors_preflight(self):
        origin = "http://localhost:5173"
        response = self.client.options(
            ENDPOINT,
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Access-Control-Allow-Origin"], origin)
        self.assertIn("POST", response.headers["Access-Control-Allow-Methods"])
