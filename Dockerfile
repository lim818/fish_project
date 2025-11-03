# Use Python 3.10 slim image
FROM python:3.10-slim

# Install system dependencies for OpenCV and other libraries
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy project files first
COPY fish_classifier_project/ /app/

# Install Python dependencies
# Note: We're using CPU versions to reduce image size
# NEW:
RUN pip install --no-cache-dir -r requirements-docker.txt

# Create necessary directories
RUN mkdir -p logs media/uploads/fish_images

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=fish_classifier_project.settings

# Expose port
EXPOSE 8000

# Run migrations and start server
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]