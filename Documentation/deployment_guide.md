# Ryoreach AI Deployment Guide

## Local Deployment

### Standard Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Copy and edit configuration
cp .env.example .env
# Edit SECRET_KEY, AI settings, etc.

# Start the server
uvicorn Backend.app:app --host 127.0.0.1 --port 8765
```

### Production Setup with Process Manager
```bash
# Using Gunicorn with Uvicorn workers
gunicorn Backend.app:app \
    --worker-class uvicorn.workers.UvicornWorker \
    --workers 4 \
    --bind 127.0.0.1:8765 \
    --timeout 300 \
    --access-logfile logs/access.log \
    --error-logfile logs/error.log
```

### Windows Service
Use NSSM (Non-Sucking Service Manager) to run as a Windows service:
```powershell
nssm install RyoreachAI "C:\Python310\python.exe" "-m uvicorn Backend.app:app --host 127.0.0.1 --port 8765"
nssm set RyoreachAI AppDirectory "C:\RyoreachAI"
nssm start RyoreachAI
```

## Cloud Deployment

### Docker Deployment
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8765
CMD ["uvicorn", "Backend.app:app", "--host", "0.0.0.0", "--port", "8765"]
```

```bash
docker build -t ryoreachai-backend .
docker run -d -p 8765:8765 -v ryoreachai_data:/root/.ryoreachai ryoreachai-backend
```

### Docker Compose
```yaml
version: '3.8'
services:
  backend:
    build: .
    ports:
      - "8765:8765"
    volumes:
      - ryoreachai_data:/root/.ryoreachai
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - ENVIRONMENT=production
      - AI_USE_GPU=false
    restart: unless-stopped

volumes:
  ryoreachai_data:
```

### Kubernetes
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ryoreachai-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ryoreachai-backend
  template:
    metadata:
      labels:
        app: ryoreachai-backend
    spec:
      containers:
      - name: backend
        image: ryoreachai/backend:latest
        ports:
        - containerPort: 8765
        env:
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: ryoreachai-secrets
              key: secret-key
        volumeMounts:
        - name: data
          mountPath: /root/.ryoreachai
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: ryoreachai-data
```

## Performance Tuning

### GPU Acceleration
```bash
# NVIDIA CUDA
pip install onnxruntime-gpu
# Set environment
export AI_USE_GPU=true
export AI_DEVICE=cuda

# Apple Metal
export AI_DEVICE=mps
```

### Memory Optimization
```python
# In config.py
AI_CACHE_SIZE = 50  # Reduce from default 100
AI_BATCH_SIZE = 2   # Reduce for low memory
```

### Concurrency
```bash
# Increase workers for CPU-bound tasks
uvicorn ... --workers 8

# Or use asynchronous workers
gunicorn ... --worker-class uvicorn.workers.UvicornWorker --workers 4
```

## Monitoring

### Health Checks
```bash
# Simple health check
curl http://127.0.0.1:8765/health

# System information
curl http://127.0.0.1:8765/api/v1/health/system
```

### Logging
Logs are stored at `~/.ryoreachai/logs/` in JSON format:
```json
{
  "timestamp": "2024-01-01T00:00:00.000Z",
  "level": "INFO",
  "name": "Ryoreach AI",
  "message": "Server started"
}
```

### Metrics
Add Prometheus metrics endpoint if needed:
```python
from prometheus_fastapi_instrumentator import Instrumentator
Instrumentator().instrument(app).expose(app)
```

## Backup and Recovery

```bash
# Backup database
cp ~/.ryoreachai/ryoreachai.db ~/.ryoreachai/backups/

# Backup config
cp ~/.ryoreachai/config/* ~/.ryoreachai/backups/config/

# Restore
cp ~/.ryoreachai/backups/ryoreachai.db ~/.ryoreachai/
```
