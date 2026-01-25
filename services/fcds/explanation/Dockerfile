FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY . /app/services/fcds/explanation/

# Copy shared modules
COPY ../../../shared /app/shared/

# Set Python path
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8113

# Run service
CMD ["python", "-m", "services.fcds.explanation.main"]
