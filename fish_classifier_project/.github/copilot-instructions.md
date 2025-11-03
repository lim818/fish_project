# Copilot instructions for fish_classifier_project

Be concise and operate on the repository files listed below. Target changes to the smallest number
of files necessary and preserve model-loading conventions. When in doubt, run the repo-specific
management commands (examples below) before modifying the pipeline.

Key entry points and patterns
- Pipeline singleton: `fish_app/fish_pipeline.py` provides `get_fish_pipeline()` and
  `FishPipeline.process_image(image_path)` — prefer this for end-to-end image processing.
- Embedding classifier: `fish_app/inference.py` implements `EmbeddingClassifier`. It expects
  RGB numpy arrays (224x224 via its transform) and returns lists of PredictionResult objects
  with fields like `.name`, `.accuracy`, `.distance`.
- Models directory: settings declare `AI_MODELS_DIR = BASE_DIR / 'models'`. Model files must
  live in `models/` (e.g. `best(detection).pt`, `best_model(segmentationDONEFINAL).pth`,
  `stable_embedding_model.pth`, `fish_dataset_embeddings.pt`). Use `settings.AI_MODELS_DIR` when
  referencing model files in code.
- Media/uploads: uploaded images are stored under `media/uploads/fish_images/` and the
  `FishClassification` model uses `uploaded_image` with that upload path.

Developer commands (most useful)
- Standard Django: `python manage.py migrate`, `python manage.py runserver`
- Project helpers: `python manage.py check_models`,
  `python manage.py populate_fish_species`,
  `python manage.py test_pipeline --image-path path/to/image.jpg`

Project conventions & gotchas (don't change these silently)
- Image format: pipeline code uses OpenCV (BGR). Convert to RGB before passing to
  `EmbeddingClassifier` (see `classify_fish_embedding` in `fish_pipeline.py`).
- Model-loading: `FishPipeline.load_models()` sets `self.models_loaded`. Management commands
  assume this flag; return early if models are missing.
- Return pattern: many pipeline functions return dicts with `{'success': bool, 'message': str}`.
  Preserve that shape for commands and management scripts.
- Types: `EmbeddingClassifier` may return numpy types — cast to native Python types (float/int)
  before JSON serialization or DB writes (existing code already casts top predictions to float).
- Logging: use project loggers (`fish_app` or `EmbeddingClassifier`) instead of prints —
  logging configuration is in `settings.py` and writes to `logs/django.log`.

Where to look for implementation examples
- Detection + cropping + segmentation + classification: `fish_app/fish_pipeline.py`
- Embedding model + transforms + postprocessing: `fish_app/inference.py`
- DB models and JSON storage: `fish_app/models.py`
- Management command patterns: `fish_app/management/commands/*.py`

Small examples
- Call pipeline from code:
  pipeline = get_fish_pipeline()
  result = pipeline.process_image('path/to.jpg')

Notes on environment
- Large model files are checked into `models/`; local dev may need CPU-only loading. Code
  already sets device with `torch.device('cuda' if torch.cuda.is_available() else 'cpu')`.

If you want additions (example test harness, CI steps, or a “how to debug” section with
sample log outputs), tell me which section to expand and I will iterate.
