# Quick Start Guide

Get up and running with Persona Image Generation in 5 minutes!

## Prerequisites

- Docker Desktop installed
- 8GB+ RAM
- 10GB free disk space

## Installation (3 Steps)

### 1. Setup Environment

```bash
# Clone and enter directory
cd persona-image-service

# Copy environment file
cp .env.example .env

# Create storage directories
mkdir -p storage/{uploads,outputs,models,temp}
```

### 2. Build and Start

```bash
# Build images
docker-compose build

# Initialize Airflow (first time only)
docker-compose up airflow-init

# Start all services
docker-compose up -d
```

### 3. Verify

Wait 1-2 minutes for services to start, then check:

```bash
# Check service status
docker-compose ps

# All services should be "Up" and "healthy"
```

## Access Services

Open in your browser:

- **Streamlit UI**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs
- **Airflow**: http://localhost:8080 (login: admin/admin)

## First Generation

1. Go to http://localhost:8501
2. Upload a photo with a clear face
3. Enter prompt: "professional headshot in modern office"
4. Click "Generate Image"
5. Wait 30-60 seconds
6. Download your result!

## Quick Commands

```bash
# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Restart a service
docker-compose restart backend

# Clean up
docker-compose down -v  # ⚠️ Removes all data
```

## Troubleshooting

### Services won't start
```bash
# Check Docker is running
docker ps

# Restart Docker Desktop
# Then: docker-compose up -d
```

### "Out of memory" error
Edit `.env`:
```bash
IMAGE_WIDTH=384
IMAGE_HEIGHT=384
```
Then: `docker-compose restart`

### Face not detected
- Use well-lit, frontal face photos
- Face should be clearly visible
- Minimum resolution: 256x256

### Generation is slow
First generation downloads models (~5GB), this is normal.
Subsequent generations: 30-60 seconds.

## GPU Support (Optional)

If you have NVIDIA GPU:

1. Install [nvidia-docker2](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)

2. Edit `.env`:
   ```bash
   DEVICE=cuda
   ```

3. Restart:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

Generation will be 3-5x faster!

## Next Steps

- Read [README.md](README.md) for full documentation
- Explore API at http://localhost:8000/docs
- Check Airflow DAG at http://localhost:8080
- Customize settings in `.env`

## Getting Help

- Check logs: `docker-compose logs -f [service-name]`
- View API errors at http://localhost:8000/docs
- Check Airflow task logs at http://localhost:8080

## Common Settings

Edit `.env` to customize:

```bash
# Fast mode (lower quality, faster)
SD_NUM_INFERENCE_STEPS=1
IMAGE_WIDTH=384
IMAGE_HEIGHT=384

# High quality mode (slower)
SD_NUM_INFERENCE_STEPS=4
IMAGE_WIDTH=768
IMAGE_HEIGHT=768

# CPU only (no GPU)
DEVICE=cpu
```

Remember to restart after changing `.env`:
```bash
docker-compose restart
```

---

**Ready to generate!** 🎨