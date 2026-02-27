# Use the official Python 3.11 image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies (needed for compiling some python packages)
RUN apt-get update && apt-get install -y build-essential curl && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model explicitly for HF Spaces
RUN python -m spacy download en_core_web_sm

# Copy the entire backend directory
COPY . .

# Hugging Face Spaces requires exposing port 7860 by default
ENV PORT=7860
EXPOSE 7860

# Run the FastAPI application
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
