# Persona Image Generation Microservice

A production-ready microservice for generating AI persona images using Stable Diffusion Turbo and InsightFace face swapping technology.

## Features

- **Streamlit Frontend**: User-friendly web interface for image upload and prompt input
- **FastAPI Backend**: RESTful API with comprehensive endpoints for generation and status tracking
- **Airflow Orchestration**: 8-task DAG pipeline for robust ML workflow management
- **Face Swap Technology**: InsightFace integration for high-quality face swapping
- **Stable Diffusion Turbo**: Fast, high-quality image generation (1-4 steps)
- **GPU/CPU Auto-Detection**: Automatically uses available hardware
- **Docker Compose**: Complete stack deployment with one command
- **Comprehensive Logging**: JSON and text-based logging with proper error handling
- **Local Storage**: No external dependencies (S3 optional for future)

## Architecture

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Streamlit  │─────▶│   FastAPI    │─────▶│   Airflow    │
│   Frontend   │      │   Backend    │      │     DAG      │
└──────────────┘      └──────────────┘      └──────────────┘
                              │                      │
                              ▼                      ▼
                      ┌──────────────┐      ┌──────────────┐
                      │    Redis     │      │  PostgreSQL  │
                      └──────────────┘      └──────────────┘
                                                    │
                                                    ▼
                                            ┌──────────────┐
                                            │  ML Models   │
                                            │  - SD Turbo  │
                                            │  - InsightFace│
                                            └──────────────┘
```

## Pipeline Workflow

The Airflow DAG orchestrates an 8-task pipeline:

1. **Validate Input** - Validate uploaded image and prompt
2. **Extract Face** - Extract face embedding using InsightFace
3. **Enhance Prompt** - Enhance user prompt with quality tokens
4. **Generate SD Image** - Generate base image with Stable Diffusion Turbo
5. **Face Swap** - Swap user's face into generated image
6. **Post-Process** - Apply enhancements (sharpening, color balance)
7. **Save Output** - Save final image to outputs directory
8. **Cleanup** - Remove temporary files

## Quick Start

### Prerequisites

- Docker and Docker Compose
- 8GB+ RAM (16GB recommended for GPU)
- GPU with CUDA support (optional but recommended)
- 10GB+ free disk space

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd persona-image-service
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   # Edit .env if needed
   ```

3. **Create storage directories**
   ```bash
   mkdir -p storage/uploads storage/outputs storage/models
   ```

4. **Build and start services**
   ```bash
   docker-compose up -d
   ```

5. **Initialize Airflow (first time only)**
   ```bash
   docker-compose up airflow-init
   ```

6. **Access the services**
   - Streamlit UI: http://localhost:8501
   - FastAPI Docs: http://localhost:8000/docs
   - Airflow UI: http://localhost:8080 (admin/admin)

## Usage

### Web Interface (Streamlit)

1. Open http://localhost:8501
2. Upload an image with a clear face
3. Enter your prompt (e.g., "professional headshot in modern office")
4. Adjust settings (optional):
   - Style preset
   - Inference steps (1-4 recommended for SD-Turbo)
   - Image dimensions
   - Negative prompt
5. Click "Generate Image"
6. Monitor progress in real-time
7. Download the result

### API Usage

**Generate Image:**
```bash
curl -X POST "http://localhost:8000/api/v1/generate" \
  -F "image=@face.jpg" \
  -F "prompt=astronaut in space, cinematic lighting"
```

**Check Status:**
```bash
curl "http://localhost:8000/api/v1/status/{task_id}"
```

**Download Result:**
```bash
curl "http://localhost:8000/api/v1/result/{task_id}" -o output.png
```

## Configuration

### Environment Variables

Key variables in `.env`:

```bash
# Device Selection
DEVICE=auto  # auto, cuda, or cpu

# Stable Diffusion
SD_MODEL_ID=stabilityai/sd-turbo
SD_NUM_INFERENCE_STEPS=4
SD_GUIDANCE_SCALE=0.0

# InsightFace
INSIGHTFACE_MODEL=buffalo_l
FACE_DETECTION_THRESHOLD=0.5

# Image Settings
IMAGE_WIDTH=512
IMAGE_HEIGHT=512
MAX_UPLOAD_SIZE_MB=10

# Storage
STORAGE_TYPE=local
LOCAL_STORAGE_PATH=/app/storage
```

### GPU Support

For NVIDIA GPU support:

1. Install [nvidia-docker2](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)

2. Update `docker-compose.yaml` for GPU access:
   ```yaml
   airflow-worker:
     deploy:
       resources:
         reservations:
           devices:
             - driver: nvidia
               count: 1
               capabilities: [gpu]
   ```

3. Set `DEVICE=cuda` in `.env`

## Project Structure

```
persona-image-service/
├── frontend/                   # Streamlit UI
│   ├── streamlit_app.py       # Main application
│   └── requirements.txt
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py            # FastAPI app
│   │   ├── api/routes.py      # API endpoints
│   │   ├── core/
│   │   │   ├── config.py      # Configuration
│   │   │   └── airflow_client.py
│   │   └── utils/
│   │       ├── storage.py     # File management
│   │       └── validators.py  # Input validation
│   └── requirements.txt
├── airflow/                    # Airflow orchestration
│   ├── dags/
│   │   └── persona_image_generation.py  # Main DAG
│   └── plugins/
│       └── operators/         # Custom operators
├── ml_models/                  # ML model implementations
│   ├── face_extraction/       # InsightFace wrapper
│   ├── stable_diffusion/      # SD Turbo wrapper
│   └── face_swap/             # Face swapping logic
├── shared/                     # Shared modules
│   ├── schemas.py             # Pydantic models
│   ├── constants.py           # Constants
│   └── logging_config.py      # Logging setup
├── storage/                    # Local storage
│   ├── uploads/               # User uploads
│   ├── outputs/               # Generated images
│   └── models/                # Downloaded models
└── docker-compose.yaml         # Full stack orchestration
```

## API Reference

### Endpoints

#### `POST /api/v1/generate`
Generate a persona image.

**Request:**
- `image`: Image file (multipart/form-data)
- `prompt`: Text prompt (string)
- `negative_prompt`: Negative prompt (optional)
- `style`: Style preset (optional)
- `num_inference_steps`: Steps (1-50, default: 4)
- `guidance_scale`: Guidance (0.0-20.0, default: 0.0)
- `width`: Width in pixels (256-1024, multiple of 8)
- `height`: Height in pixels (256-1024, multiple of 8)

**Response:**
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "Generation started",
  "created_at": "2024-01-01T00:00:00"
}
```

#### `GET /api/v1/status/{task_id}`
Get task status.

**Response:**
```json
{
  "task_id": "uuid",
  "status": "running",
  "current_task": "generate_sd_image",
  "progress": 50,
  "result_url": null,
  "error": null
}
```

#### `GET /api/v1/result/{task_id}`
Download generated image (returns PNG file).

#### `GET /api/v1/health`
Health check endpoint.

## Troubleshooting

### Common Issues

**1. Out of Memory**
- Reduce image dimensions (e.g., 512x512 instead of 1024x1024)
- Use CPU instead of GPU for inference
- Increase Docker memory allocation

**2. Face Detection Failed**
- Ensure face is clearly visible and frontal
- Image should be well-lit
- Face should occupy at least 20% of image

**3. Slow Generation**
- Check if GPU is being used (`DEVICE=cuda`)
- Reduce inference steps (SD-Turbo works with 1-4 steps)
- Ensure no other GPU-intensive processes are running

**4. Airflow DAG Not Appearing**
```bash
# Restart scheduler
docker-compose restart airflow-scheduler

# Check logs
docker-compose logs airflow-scheduler
```

**5. Model Download Issues**
Models are downloaded automatically on first use. If download fails:
- Check internet connection
- Increase timeout in model loaders
- Manually download models to `storage/models/`

## Development

### Running Tests
```bash
# Backend tests
cd backend
pytest tests/

# Full integration test
python tests/test_integration.py
```

### Adding Custom Operators
1. Create operator in `airflow/plugins/operators/`
2. Import in `airflow/plugins/operators/__init__.py`
3. Use in DAG: `from airflow.plugins.operators import CustomOperator`

### Extending the Pipeline
Edit `airflow/dags/persona_image_generation.py` to add tasks:
```python
new_task = PythonOperator(
    task_id='new_task',
    python_callable=my_function
)
# Add to pipeline
... >> new_task >> cleanup
```

## Performance Optimization

### CPU Optimization
- Use smaller image dimensions
- Reduce inference steps to 1-2
- Use `buffalo_s` instead of `buffalo_l` for InsightFace

### GPU Optimization
- Enable attention slicing (enabled by default)
- Use mixed precision (float16)
- Batch multiple generations when possible

### Storage Optimization
- Enable cleanup task to remove temp files
- Implement periodic cleanup of old outputs
- Consider S3 for long-term storage

## Security Considerations

1. **Authentication**: Add authentication to FastAPI endpoints in production
2. **Rate Limiting**: Implement rate limiting to prevent abuse
3. **Input Validation**: All inputs are validated (enabled by default)
4. **File Size Limits**: Maximum 10MB uploads (configurable)
5. **CORS**: Configure allowed origins in production

## Production Deployment

### Recommendations

1. **Use reverse proxy** (nginx) for SSL termination
2. **Enable authentication** on all services
3. **Set up monitoring** (Prometheus + Grafana)
4. **Configure backups** for PostgreSQL
5. **Use managed storage** (S3, GCS) for outputs
6. **Set resource limits** in docker-compose.yaml
7. **Enable log aggregation** (ELK stack)

### Example Production docker-compose.yaml additions:
```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
    restart: unless-stopped
```

## Model Information

### Stable Diffusion Turbo
- **Model**: stabilityai/sd-turbo
- **Type**: Text-to-image diffusion model
- **Speed**: 1-4 inference steps
- **License**: Non-commercial research license

### InsightFace
- **Model**: buffalo_l
- **Purpose**: Face detection and recognition
- **Components**: Detection, alignment, embedding
- **License**: Non-commercial use

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit pull request

## License

This project is for educational and research purposes. Please review the licenses of:
- Stable Diffusion Turbo
- InsightFace
- Other dependencies

## Support

For issues and questions:
- GitHub Issues: [Create an issue]
- Documentation: This README
- API Docs: http://localhost:8000/docs

## Acknowledgments

- Stability AI for Stable Diffusion Turbo
- InsightFace team for face analysis models
- Apache Airflow for workflow orchestration
- FastAPI and Streamlit communities

---

Built with ❤️ for the AI community