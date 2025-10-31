FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY dexcom_nightscout_sync.py .

# Make the script executable
RUN chmod +x dexcom_nightscout_sync.py

# Set default environment variables (overridden by docker-compose or runtime)
ENV SYNC_INTERVAL_MINUTES=5
ENV LOOKBACK_HOURS=24

# Run the sync script
CMD ["python", "-u", "dexcom_nightscout_sync.py"]
