from ultralytics import YOLO

from labels import native

CONFIDENCE = 0.4  # ignore weaker detections
IOU = 0.5         # boxes overlapping more than this are merged (NMS)
model = YOLO("yolov8n.pt")  # downloads on the first run


def detect(img, lang):
    result = model.predict(img, conf=CONFIDENCE, iou=IOU,
                           agnostic_nms=True, verbose=False)[0]
    counts, objects = {}, []
    for box in result.boxes:
        label = native(result.names[int(box.cls)], lang)
        counts[label] = counts.get(label, 0) + 1
        objects.append({
            "label": label,
            "index": counts[label],
            "confidence": round(float(box.conf), 2),
            "box": [round(v) for v in box.xyxy[0].tolist()],
        })
    return {"language": lang, "total_objects": len(objects),
            "counts": counts, "objects": objects}
