# Use Python 3.12 slim image for smaller size
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Create a non-root user for security
RUN groupadd -r llmuser && useradd -r -g llmuser llmuser

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir fastmcp>=2.12.2

# Copy application code
COPY server.py .

# Create default data directory and set permissions
RUN mkdir -p /app/data && \
    chown -R llmuser:llmuser /app

# Switch to non-root user
USER llmuser

# Environment variable for data directory (can be overridden)
ENV DATA_DIR=/app/data

# Use environment variable in startup command
CMD python server.py --data-dir "${DATA_DIR}"