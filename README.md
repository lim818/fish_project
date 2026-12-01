# Fish Image Classification

A Django prototype for reviewing fish species predictions from photographs. It combines detection, segmentation and embedding retrieval, then lets a reviewer correct the species label before saving the result.

## Problem and workflow

Photographs may contain more than one fish. If an image is tagged with a single species, it leaves the reviewer to identify which fish the prediction refers to. This academic project explores a per-fish workflow for fisheries staff and researchers reviewing catch photos. A reviewer uploads an image, inspects the detections and suggested species, and can keep or correct the labels. When the pipeline detects a reference object, it can also estimate dimensions from the image.

![Local Django upload screen before analysis](docs/images/upload-screen.png)

The screenshot shows the Django app running locally with an empty database. The web interface starts without model files. Analysis requires the four project artifacts listed below.

## Architecture

```mermaid
flowchart LR
    UI[Browser upload and review] --> API[Django views and JSON endpoints]
    API --> MEDIA[(Local image storage)]
    API --> PIPE[Fish inference pipeline]
    PIPE --> DET[YOLO11 detection and crops]
    DET --> SEG[FPN and ResNet101 mask]
    DET --> RET[ViT embeddings and FAISS retrieval]
    DET --> SIZE[OpenCV reference-based size estimate]
    SEG --> API
    RET --> API
    SIZE --> API
    API --> DB[(SQLite classifications)]
    API --> UI
```

- [Django views](fish_classifier_project/fish_app/views.py) separate upload, analysis and manual correction. Image files live in local media storage, with prediction data and edits in SQLite.
- [Detection and segmentation](fish_classifier_project/fish_app/fish_pipeline.py) give the reviewer an image region and mask per fish. The classifier uses the detection crop as its input. The mask is generated for display.
- [Embedding retrieval](fish_classifier_project/fish_app/inference.py) compares a crop against reference embeddings using FAISS and returns ranked candidate labels. These scores help a reviewer compare candidates. Calibration has yet to be measured.
- [Size estimation](fish_classifier_project/fish_app/size_estimation.py) uses a recognized reference object's dimensions for scale and a detection bounding box for fish dimensions. Camera angle and placement affect the estimate. The current app leaves weight unavailable.

## Run locally

Use Python 3.11. From the repository root:

```sh
cd fish_classifier_project
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-docker.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Open `http://127.0.0.1:8000/`. The focused runtime requirements are in `requirements-docker.txt`, which also works outside Docker. The larger `requirements.txt` records the original experiment environment. To use CPU-only PyTorch on Windows or Linux, run the following command after upgrading pip and before installing the runtime requirements:

```sh
python -m pip install --extra-index-url https://download.pytorch.org/whl/cpu "torch==2.6.0+cpu" "torchvision==0.21.0+cpu"
```

For a stable local Django signing key across restarts, copy [`.env.example`](fish_classifier_project/.env.example) to `.env` in the same directory and supply your own `DJANGO_SECRET_KEY`. With local debug enabled, the app can generate a temporary key. Disabling debug requires a configured key and should be paired with explicit allowed hosts.

### Run inference with project artifacts

Place these trusted artifacts in `fish_classifier_project/models/`. The public clone excludes checkpoints and the embedding dataset.

| File | Purpose |
| --- | --- |
| `best(detection).pt` | YOLO11 fish detector |
| `best_model(segmentationDONEFINAL).pth` | FPN segmentation checkpoint |
| `stable_embedding_model.pth` | ViT embedding classifier checkpoint |
| `fish_dataset_embeddings.pt` | Reference embeddings plus label mappings |

From the Django project directory:

```sh
python manage.py check_models
python manage.py test_pipeline --image-path /path/to/fish-photo.jpg
```

`check_models` checks file presence. The second command loads the artifacts and runs inference. The ViT initialization also uses pretrained backbone weights and may download them if they are absent from the local cache.

### Docker development

Create an empty `fish_classifier_project/db.sqlite3` file before the first run, or keep the existing file if you already ran migrations locally. Then run `docker compose up --build` from the repository root. Compose binds the development app to `127.0.0.1:8000`, runs migrations on startup and mounts the local model directory read-only. Create that directory before starting Compose if you have not run the app locally.

## Verification and limitations

Run `python manage.py check` and `python manage.py test` from the Django project directory. The smoke tests cover the upload page, statistics, file upload, artifact checks and the pipeline command’s handling of a simulated result. They run without checkpoints.

The application records per-image processing time. This repository does not include a reproducible evaluation dataset or verified accuracy and latency results for the checked-in pipeline. The history, species and detail routes reference templates that are absent from this checkout. Before deployment, the highest priorities are versioned model artifacts, a labeled holdout set, consistent measurements by species and image conditions, and access control and upload validation. Useful evaluation includes detection and segmentation quality, top-k classification accuracy, size error and latency distributions.
