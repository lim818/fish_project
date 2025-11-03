# fish_app/fish_pipeline.py - Updated
import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
import torchvision.transforms as transforms
# Removed: from torchvision.models import efficientnet_b0
import segmentation_models_pytorch as smp
from ultralytics import YOLO
import time
import os
from django.conf import settings
import logging
import io
import base64

# --- Imports ---
from .inference import EmbeddingClassifier
from .size_estimation import detect_reference_object, estimate_fish_size, draw_size_estimation

logger = logging.getLogger(__name__)

class FishPipeline:
    def __init__(self):
        self.models_loaded = False
        self.detection_model = None
        self.segmentation_model = None
        # --- MODIFIED: Renamed for clarity ---
        self.embedding_classifier = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # --- REMOVED: fish_classes is no longer needed as the new model has its own class list ---
        
        self.models_dir = getattr(settings, 'BASE_DIR', '.')
        self.load_models()

    def load_models(self):
        """Load all AI models, including the new EmbeddingClassifier"""
        try:
            models_dir = os.path.join(self.models_dir, 'models')
            
            # --- Detection Model (Unchanged) ---
            detection_path = os.path.join(models_dir, 'best(detection).pt')
            if os.path.exists(detection_path):
                self.detection_model = YOLO(detection_path)
                logger.info("YOLOv11 detection model loaded successfully")
            else:
                logger.error(f"Detection model not found at {detection_path}")

            # --- Segmentation Model (Unchanged) ---
            segmentation_path = os.path.join(models_dir, 'best_model(segmentationDONEFINAL).pth')
            if os.path.exists(segmentation_path):
                self.segmentation_model = smp.FPN(
                    encoder_name="resnet101",
                    encoder_weights=None,
                    in_channels=3,
                    classes=1,
                    activation='sigmoid'
                )
                checkpoint = torch.load(segmentation_path, map_location=self.device)
                # (loading logic is unchanged)
                state_dict_key = 'model_state_dict' if 'model_state_dict' in checkpoint else None
                if state_dict_key:
                    self.segmentation_model.load_state_dict(checkpoint[state_dict_key])
                else:
                    self.segmentation_model.load_state_dict(checkpoint)
                self.segmentation_model.to(self.device)
                self.segmentation_model.eval()
                logger.info("FPN-ResNet101 segmentation model loaded successfully")
            else:
                logger.error(f"Segmentation model not found at {segmentation_path}")

            # --- NEW: Load the Embedding Classifier ---
            try:
                embedding_model_path = os.path.join(models_dir, 'stable_embedding_model.pth')
                embedding_dataset_path = os.path.join(models_dir, 'fish_dataset_embeddings.pt')

                if os.path.exists(embedding_model_path) and os.path.exists(embedding_dataset_path):
                    config = {
                        'log_level': 'INFO',
                        'dataset': {'path': embedding_dataset_path},
                        'model': {
                            'path': embedding_model_path,
                            'device': self.device.type
                        }
                    }
                    self.embedding_classifier = EmbeddingClassifier(config)
                    logger.info("EmbeddingClassifier loaded successfully.")
                else:
                    logger.error(f"Embedding model or dataset not found. Searched for {embedding_model_path} and {embedding_dataset_path}")
            except Exception as e:
                logger.error(f"Failed to load EmbeddingClassifier: {e}", exc_info=True)


            # --- MODIFIED: Updated check for loaded models ---
            self.models_loaded = (
                self.detection_model is not None and 
                self.segmentation_model is not None and 
                self.embedding_classifier is not None
            )
            
            if self.models_loaded:
                logger.info("All models loaded successfully")
            else:
                logger.error("Failed to load one or more models")

        except Exception as e:
            logger.error(f"Error loading models: {str(e)}", exc_info=True)
            self.models_loaded = False

    # --- detect_fish and crop_fish_from_detection methods are unchanged ---

    def detect_fish(self, image):
        try:
            if self.detection_model is None: return []
            results = self.detection_model(image, conf=0.4)
            detections = []
            img_h, img_w = image.shape[:2]
            for result in results:
                if result.boxes is not None:
                    for box in result.boxes:
                        x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                        confidence = float(box.conf[0].cpu().numpy())
                        x1, y1 = max(0, x1), max(0, y1)
                        x2, y2 = min(img_w, x2), min(img_h, y2)
                        if x2 > x1 and y2 > y1:
                            detections.append({'bbox': [x1, y1, x2, y2], 'confidence': confidence})
            detections.sort(key=lambda x: x['confidence'], reverse=True)
            logger.info(f"Detected {len(detections)} fish")
            return detections
        except Exception as e:
            logger.error(f"Error in fish detection: {str(e)}", exc_info=True)
            return []

    def crop_fish_from_detection(self, image, bbox, padding=20):
        try:
            x1, y1, x2, y2 = bbox
            h, w = image.shape[:2]
            x1_padded, y1_padded = max(0, x1 - padding), max(0, y1 - padding)
            x2_padded, y2_padded = min(w, x2 + padding), min(h, y2 + padding)
            fish_crop = image[y1_padded:y2_padded, x1_padded:x2_padded]
            if fish_crop.shape[0] < 32 or fish_crop.shape[1] < 32:
                logger.warning(f"Cropped fish too small: {fish_crop.shape}")
                return None
            return fish_crop
        except Exception as e:
            logger.error(f"Error cropping fish: {str(e)}", exc_info=True)
            return None
            
    # --- segment_fish_crop is unchanged ---
    def segment_fish_crop(self, fish_crop):
        try:
            if self.segmentation_model is None: return False, None
            transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((512, 512)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])
            fish_crop_rgb = cv2.cvtColor(fish_crop, cv2.COLOR_BGR2RGB)
            input_tensor = transform(fish_crop_rgb).unsqueeze(0).to(self.device)
            with torch.no_grad():
                prediction = self.segmentation_model(input_tensor)
                mask = (torch.sigmoid(prediction) > 0.55)
            return True, mask.cpu().numpy()
        except Exception as e:
            logger.error(f"Error in fish segmentation: {str(e)}", exc_info=True)
            return False, None

    # fish_app/fish_pipeline.py

    # --- REPLACED: classify_fish_crop is replaced with classify_fish_embedding ---
# fish_app/fish_pipeline.py

    def classify_fish_embedding(self, fish_crop):
        """
        Classifies a fish crop using the EmbeddingClassifier.
        The input image is a NumPy array (BGR format from OpenCV).
        """
        try:
            if self.embedding_classifier is None: 
                return "Unknown", 0.0, []
            
            # The classifier expects an RGB image, so we convert BGR to RGB
            fish_crop_rgb = cv2.cvtColor(fish_crop, cv2.COLOR_BGR2RGB)
            
            # This call returns a list of PredictionResult objects
            prediction_results = self.embedding_classifier(fish_crop_rgb)

            if not prediction_results:
                return "Unknown", 0.0, []

            # Extract top prediction details
            top_prediction = prediction_results[0]
            predicted_class = top_prediction.name
            
            # --- FIX: Cast the numpy.float32 to a standard Python float ---
            classification_confidence = float(top_prediction.accuracy)

            # --- FIX: Cast all values in the list comprehension to floats ---
            top_predictions_formatted = [
                {
                    'class': r.name, 
                    'confidence': float(r.accuracy), 
                    'distance': float(r.distance)
                }
                for r in prediction_results[:3] # Get top 3
            ]

            return predicted_class, classification_confidence, top_predictions_formatted
        
        except Exception as e:
            logger.error(f"Error in fish embedding classification: {str(e)}", exc_info=True)
            return "Unknown", 0.0, []

# fish_app/fish_pipeline.py

    def process_image(self, image_path):
        try:
            start_time = time.time()
            if not self.models_loaded:
                return {'success': False, 'message': 'AI models not loaded properly'}

            # Load image and detect reference object
            image = cv2.imread(image_path)
            
            if image is None:
                return {'success': False, 'message': 'Could not load image'}
            logger.info(f"Processing image: {image_path}")

            # Try to find a reference object (credit card or coins)
            reference_info = None
            for ref_type in ['credit_card', 'coin_quarter', 'coin_penny']:
                reference_info = detect_reference_object(image, ref_type)
                if reference_info:
                    logger.info(f"Found reference object: {ref_type}")
                    break
            
            # Continue with fish detection
            detections = self.detect_fish(image)
            if not detections:
                return {'success': False, 'message': 'No fish detected in the image'}

            all_fish_results = []
            for i, detection in enumerate(detections):
                bbox = detection['bbox']
                detection_confidence = float(detection['confidence'])
                
                logger.info(f"Processing fish {i+1}: bbox={bbox}, conf={detection_confidence:.3f}")

                fish_crop = self.crop_fish_from_detection(image, bbox)
                if fish_crop is None:
                    logger.warning(f"Failed to crop fish {i+1}")
                    continue
                
                segmentation_success, mask_numpy_array = self.segment_fish_crop(fish_crop)
                segmentation_data_for_frontend = None
                if segmentation_success and mask_numpy_array is not None:
                    try:
                        processed_mask_np = np.squeeze(mask_numpy_array).astype(np.uint8) * 255
                        num_labels, labels_im, stats, centroids = cv2.connectedComponentsWithStats(processed_mask_np, connectivity=8)
                        cleaned_mask_np = processed_mask_np
                        if num_labels > 1:
                            areas = stats[1:, cv2.CC_STAT_AREA]
                            largest_component_label = np.argmax(areas) + 1
                            cleaned_mask_np = np.zeros_like(processed_mask_np)
                            cleaned_mask_np[labels_im == largest_component_label] = 255
                        
                        pil_mask_image = Image.fromarray(cleaned_mask_np, mode='L')
                        byte_buffer = io.BytesIO()
                        pil_mask_image.save(byte_buffer, format="PNG")
                        base64_encoded_mask = base64.b64encode(byte_buffer.getvalue()).decode('utf-8')
                        
                        segmentation_data_for_frontend = {
                            'mask_base64': base64_encoded_mask,
                            'mask_shape': cleaned_mask_np.shape
                        }
                    except Exception as e:
                        logger.error(f"Error converting/cleaning segmentation mask to base64: {str(e)}", exc_info=True)
                        segmentation_success = False

                predicted_class, classification_confidence, top3_predictions = self.classify_fish_embedding(fish_crop)
                
                # Estimate fish size if reference object was found
                size_data = None
                if reference_info:
                    size_data = estimate_fish_size(image, bbox, reference_info)
                    if size_data:
                        # Draw size visualization on a copy of the crop
                        visualized_crop = draw_size_estimation(fish_crop.copy(), 
                                                            [0, 0, fish_crop.shape[1], fish_crop.shape[0]], 
                                                            size_data,
                                                            reference_info)
                        # Convert visualization to base64 for frontend
                        _, img_encoded = cv2.imencode('.jpg', visualized_crop)
                        vis_base64 = base64.b64encode(img_encoded).decode('utf-8')
                        size_data['visualization'] = vis_base64
                
                fish_result = {
                    'fish_index': i,
                    'bbox': bbox,
                    'detection_confidence': detection_confidence,
                    'predicted_class': predicted_class,
                    'classification_confidence': classification_confidence,
                    'segmentation_success': segmentation_success,
                    'segmentation_data': segmentation_data_for_frontend,
                    'top3_predictions': top3_predictions,
                    'crop_size': fish_crop.shape[:2],
                    'size_estimation': size_data
                }
                all_fish_results.append(fish_result)
                logger.info(f"Fish {i+1} classified as: {predicted_class} ({classification_confidence:.3f})")

            if not all_fish_results:
                return {'success': False, 'message': 'Failed to process any detected fish'}

            processing_time = time.time() - start_time
            result = {
                'success': True,
                'total_fish': len(all_fish_results),
                'all_fish_results': all_fish_results,
                'processing_time': f"{processing_time:.2f}s",
                'model_version': 'FishNet-v3.0-ViT-Embedding',
                'pipeline_steps': ['Detection (YOLOv11)', 'Cropping', 'Segmentation (FPN-ResNet101)', 'Classification (ViT-Embedding)']
            }
            if all_fish_results:
                 result.update({
                    'top_prediction': {
                        'species': all_fish_results[0]['predicted_class'],
                        'confidence': all_fish_results[0]['classification_confidence'],
                        'detection_confidence': all_fish_results[0]['detection_confidence']
                    },
                    'all_predictions': all_fish_results[0]['top3_predictions']
                })

            logger.info(f"Pipeline completed successfully in {processing_time:.2f}s. Found {len(all_fish_results)} fish.")
            return result

        except Exception as e:
            logger.error(f"Error in process_image: {str(e)}", exc_info=True)
            return {'success': False, 'message': f'Processing error: {str(e)}'}

# --- get_fish_pipeline function is unchanged ---
_fish_pipeline = None
def get_fish_pipeline():
    global _fish_pipeline
    if _fish_pipeline is None:
        _fish_pipeline = FishPipeline()
    return _fish_pipeline