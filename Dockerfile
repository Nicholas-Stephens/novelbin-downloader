FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libxml2-dev \
    libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ .
COPY frontend/ /app/frontend

# Create necessary directories
RUN mkdir -p /app/downloads /app/epubs /app/data

# Expose port
EXPOSE 6238

# Set environment variables
ENV DOWNLOAD_DIR=/app/downloads
ENV EPUB_DIR=/app/epubs
ENV DATABASE_URL=sqlite+aiosqlite:////app/data/novelbin.db

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "6238"]
