FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download YOLOv8n ONNX and OpenCV YuNet models into image layer
RUN mkdir -p /app/backend/ai_models && python -c "import urllib.request; urllib.request.urlretrieve('https://huggingface.co/Kalray/yolov8/resolve/main/yolov8n.onnx', '/app/backend/ai_models/yolov8n.onnx'); urllib.request.urlretrieve('https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx', '/app/backend/ai_models/face_detection_yunet_2023mar.onnx')"

# Copy backend source code and set up upload directories
COPY backend /app/backend
RUN mkdir -p /app/backend/uploads/resumes

# Set working directory to backend
WORKDIR /app/backend
ENV PYTHONPATH=/app/backend
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Run uvicorn server via python module
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
