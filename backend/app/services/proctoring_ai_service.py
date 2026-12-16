import os
import threading
import urllib.request
from typing import Any, Dict, List

import cv2
import numpy as np
import onnxruntime as ort


BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS_DIR = os.path.join(BACKEND_DIR, "ai_models")

YOLO_MODEL_PATH = os.path.join(MODELS_DIR, "yolov8n.onnx")
YUNET_MODEL_PATH = os.path.join(MODELS_DIR, "face_detection_yunet_2023mar.onnx")

YOLO_MODEL_URL = "https://huggingface.co/Kalray/yolov8/resolve/main/yolov8n.onnx"
YUNET_MODEL_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)

YOLO_INPUT_SIZE = 640
PERSON_CLASS_ID = 0
PERSON_CONF_THRESHOLD = 0.45
PERSON_NMS_THRESHOLD = 0.45
FACE_CONF_THRESHOLD = 0.60


class ProctoringAIService:
    """OpenCV + YOLOv8n ONNX person counter and YuNet head-direction analyzer."""

    _lock = threading.Lock()
    _yolo_session: ort.InferenceSession | None = None
    _yolo_input_name: str | None = None
    _face_detector: Any = None

    @classmethod
    def _ensure_model_file(cls, path: str, url: str) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            urllib.request.urlretrieve(url, path)

    @classmethod
    def _get_models(cls):
        if cls._yolo_session is not None and cls._face_detector is not None:
            return cls._yolo_session, cls._yolo_input_name, cls._face_detector

        with cls._lock:
            if cls._yolo_session is None:
                cls._ensure_model_file(YOLO_MODEL_PATH, YOLO_MODEL_URL)
                cls._yolo_session = ort.InferenceSession(
                    YOLO_MODEL_PATH,
                    providers=["CPUExecutionProvider"],
                )
                cls._yolo_input_name = cls._yolo_session.get_inputs()[0].name

            if cls._face_detector is None:
                cls._ensure_model_file(YUNET_MODEL_PATH, YUNET_MODEL_URL)
                cls._face_detector = cv2.FaceDetectorYN.create(
                    YUNET_MODEL_PATH,
                    "",
                    (640, 480),
                    FACE_CONF_THRESHOLD,
                    0.3,
                    5000,
                )

        return cls._yolo_session, cls._yolo_input_name, cls._face_detector

    @staticmethod
    def _letterbox(frame: np.ndarray, target_size: int = YOLO_INPUT_SIZE):
        h, w = frame.shape[:2]
        scale = min(target_size / w, target_size / h)
        new_w, new_h = int(round(w * scale)), int(round(h * scale))
        resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        pad_x = (target_size - new_w) // 2
        pad_y = (target_size - new_h) // 2
        padded = np.full((target_size, target_size, 3), 114, dtype=np.uint8)
        padded[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized
        return padded, scale, pad_x, pad_y

    @classmethod
    def _detect_persons_yolo(
        cls,
        frame: np.ndarray,
        yolo_session: ort.InferenceSession,
        input_name: str,
    ) -> List[Dict[str, Any]]:
        orig_h, orig_w = frame.shape[:2]
        padded, scale, pad_x, pad_y = cls._letterbox(frame, YOLO_INPUT_SIZE)

        rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        chw = np.transpose(rgb, (2, 0, 1))
        blob = np.expand_dims(chw, axis=0)

        outputs = yolo_session.run(None, {input_name: blob})
        # Output shape: (1, 84, 8400) -> transpose to (8400, 84)
        preds = np.squeeze(outputs[0], axis=0).T

        person_scores = preds[:, 4 + PERSON_CLASS_ID]
        mask = person_scores >= PERSON_CONF_THRESHOLD
        filtered = preds[mask]
        scores = person_scores[mask]

        if len(filtered) == 0:
            return []

        boxes_xywh: List[List[int]] = []
        confidences: List[float] = []

        for det, conf in zip(filtered, scores):
            cx, cy, bw, bh = det[0], det[1], det[2], det[3]
            x = (cx - bw / 2.0 - pad_x) / scale
            y = (cy - bh / 2.0 - pad_y) / scale
            w = bw / scale
            h = bh / scale

            x1 = max(0, min(orig_w - 1, int(round(x))))
            y1 = max(0, min(orig_h - 1, int(round(y))))
            box_w = max(1, min(orig_w - x1, int(round(w))))
            box_h = max(1, min(orig_h - y1, int(round(h))))

            boxes_xywh.append([x1, y1, box_w, box_h])
            confidences.append(float(conf))

        indices = cv2.dnn.NMSBoxes(
            boxes_xywh,
            confidences,
            PERSON_CONF_THRESHOLD,
            PERSON_NMS_THRESHOLD,
        )

        if len(indices) == 0:
            return []

        person_boxes: List[Dict[str, Any]] = []
        for idx in np.array(indices).flatten():
            x, y, w, h = boxes_xywh[idx]
            person_boxes.append({
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "confidence": round(confidences[idx], 3),
            })

        person_boxes.sort(key=lambda b: b["w"] * b["h"], reverse=True)
        return person_boxes

    @staticmethod
    def _estimate_head_direction(face_row: np.ndarray) -> str:
        # YuNet row: [x, y, w, h, re_x, re_y, le_x, le_y, nose_x, nose_y, rm_x, rm_y, lm_x, lm_y, score]
        fx, _, fw, _ = float(face_row[0]), float(face_row[1]), float(face_row[2]), float(face_row[3])
        re_x = float(face_row[4])
        le_x = float(face_row[6])
        nose_x = float(face_row[8])

        box_center_x = fx + fw / 2.0
        center_offset = (nose_x - box_center_x) / max(fw, 1.0)
        eye_span = le_x - re_x

        if eye_span > 5.0:
            eye_ratio = (nose_x - re_x) / eye_span
            if eye_ratio < 0.28 or center_offset < -0.14:
                return "RIGHT"
            if eye_ratio > 0.72 or center_offset > 0.14:
                return "LEFT"
        else:
            if center_offset < -0.15:
                return "RIGHT"
            if center_offset > 0.15:
                return "LEFT"

        return "CENTER"

    @classmethod
    def analyze_frame(cls, image_bytes: bytes) -> Dict[str, Any]:
        np_arr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("Invalid image frame")

        orig_h, orig_w = frame.shape[:2]
        yolo_session, input_name, face_detector = cls._get_models()

        person_boxes = cls._detect_persons_yolo(frame, yolo_session, input_name)

        with cls._lock:
            face_detector.setInputSize((orig_w, orig_h))
            _, raw_faces = face_detector.detect(frame)

        face_boxes: List[Dict[str, Any]] = []
        valid_face_rows: List[np.ndarray] = []

        if raw_faces is not None and len(raw_faces) > 0:
            for row in raw_faces:
                score = float(row[14])
                if score < FACE_CONF_THRESHOLD:
                    continue
                fx = max(0, int(round(float(row[0]))))
                fy = max(0, int(round(float(row[1]))))
                fw = max(1, min(orig_w - fx, int(round(float(row[2])))))
                fh = max(1, min(orig_h - fy, int(round(float(row[3])))))
                face_boxes.append({
                    "x": fx,
                    "y": fy,
                    "w": fw,
                    "h": fh,
                    "confidence": round(score, 3),
                })
                valid_face_rows.append(row)

        people_count = max(len(person_boxes), len(face_boxes))

        # Ensure every counted person has a bounding box to render on the overlay
        display_boxes = person_boxes if len(person_boxes) >= len(face_boxes) else face_boxes

        head_direction = "NO_PERSON"
        if valid_face_rows:
            # Evaluate head pose on the largest detected face (primary candidate)
            primary_idx = max(
                range(len(valid_face_rows)),
                key=lambda i: float(valid_face_rows[i][2]) * float(valid_face_rows[i][3]),
            )
            head_direction = cls._estimate_head_direction(valid_face_rows[primary_idx])
        elif people_count > 0:
            head_direction = "UNKNOWN"

        return {
            "people_count": people_count,
            "person_boxes": display_boxes,
            "face_boxes": face_boxes,
            "head_direction": head_direction,
            "frame_width": orig_w,
            "frame_height": orig_h,
        }
