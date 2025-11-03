# fish_app/views.py - Fixed version
import json
import logging
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import os
from .models import FishClassification, FishSpecies, ProcessingSession
from .fish_pipeline import get_fish_pipeline
from django.utils import timezone

logger = logging.getLogger(__name__)

def index(request):
    """Main page view"""
    context = {
        'total_classifications': FishClassification.objects.count(),
        'total_species': FishSpecies.objects.count(),
    }
    return render(request, 'fish_app/index.html', context)

@csrf_exempt
@require_http_methods(["POST"])
def upload_image(request):
    """Handle image upload"""
    try:
        if 'image' not in request.FILES:
            return JsonResponse({
                'success': False,
                'message': 'No image file provided'
            })

        image_file = request.FILES['image']
        
        # Validate file type
        if not image_file.content_type.startswith('image/'):
            return JsonResponse({
                'success': False,
                'message': 'Invalid file type. Please upload an image.'
            })

        # Generate unique filename
        import uuid
        file_extension = os.path.splitext(image_file.name)[1]
        unique_filename = f"fish_{uuid.uuid4().hex}{file_extension}"
        
        # Save image
        file_path = os.path.join('uploads/fish_images', unique_filename)
        saved_path = default_storage.save(file_path, ContentFile(image_file.read()))
        
        # Create classification record
        classification = FishClassification.objects.create(
            uploaded_image=saved_path,
            upload_timestamp=timezone.now()
        )
        
        return JsonResponse({
            'success': True,
            'classification_id': classification.id,
            'message': 'Image uploaded successfully'
        })

    except Exception as e:
        logger.error(f"Error uploading image: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Upload error: {str(e)}'
        })

@csrf_exempt
@require_http_methods(["POST"])
def analyze_image(request):
    """Analyze uploaded image using AI pipeline"""
    try:
        # Parse request data
        data = json.loads(request.body)
        classification_id = data.get('classification_id')
        
        if not classification_id:
            return JsonResponse({
                'success': False,
                'message': 'No classification ID provided'
            })

        # Get classification record
        try:
            classification = FishClassification.objects.get(id=classification_id)
        except FishClassification.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Classification record not found'
            })

        # Get full image path
        image_path = classification.uploaded_image.path
        
        if not os.path.exists(image_path):
            return JsonResponse({
                'success': False,
                'message': 'Image file not found'
            })

        # Process image through AI pipeline
        pipeline = get_fish_pipeline()
        pipeline_result = pipeline.process_image(image_path)
        
        # Check if pipeline processing was successful
        if not pipeline_result.get('success', False):
            return JsonResponse({
                'success': False,
                'message': pipeline_result.get('message', 'Pipeline processing failed')
            })

        # Extract results from pipeline
        total_fish = pipeline_result.get('total_fish', 0)
        all_fish_results = pipeline_result.get('all_fish_results', [])
        processing_time = pipeline_result.get('processing_time', '0.0s')
        model_version = pipeline_result.get('model_version', 'FishNet-v2.1')

        # Update classification record with results
        if all_fish_results:
            # Use first fish as primary result
            primary_fish = all_fish_results[0]
            
            classification.predicted_species = primary_fish.get('predicted_class', 'Unknown')
            classification.classification_confidence = primary_fish.get('classification_confidence', 0.0)
            classification.detection_confidence = primary_fish.get('detection_confidence', 0.0)
            classification.segmentation_success = primary_fish.get('segmentation_success', False)
            classification.processing_time = float(processing_time.replace('s', '')) if 's' in str(processing_time) else 0.0
            
            # Store all detection data
            classification.detection_data = {
                'total_fish': total_fish,
                'all_detections': []
            }
            
            # Store all classification data
            classification.classification_data = {
                'all_fish_results': all_fish_results,
                'model_version': model_version,
                'pipeline_steps': pipeline_result.get('pipeline_steps', [])
            }
            
            # Add individual detection data
            for fish in all_fish_results:
                classification.detection_data['all_detections'].append({
                    'bbox': fish.get('bbox', []),
                    'confidence': fish.get('detection_confidence', 0.0)
                })
        else:
            # No fish detected
            classification.predicted_species = 'No fish detected'
            classification.classification_confidence = 0.0
            classification.detection_confidence = 0.0
            classification.segmentation_success = False
            classification.processing_time = 0.0
            classification.detection_data = {'total_fish': 0, 'all_detections': []}
            classification.classification_data = {'all_fish_results': [], 'model_version': model_version}

        classification.save()

        # Prepare response - use exact same structure as pipeline_result
        response_data = {
            'success': True,
            'total_fish': total_fish,
            'all_fish_results': all_fish_results,
            'processing_time': processing_time,
            'model_version': model_version,
            'pipeline_steps': pipeline_result.get('pipeline_steps', []),
            'classification_id': classification_id
        }
        
        # Add legacy fields for backward compatibility
        if all_fish_results:
            response_data['top_prediction'] = {
                'species': all_fish_results[0].get('predicted_class', 'Unknown'),
                'confidence': all_fish_results[0].get('classification_confidence', 0.0),
                'detection_confidence': all_fish_results[0].get('detection_confidence', 0.0)
            }
            response_data['all_predictions'] = all_fish_results[0].get('top3_predictions', [])

        logger.info(f"Analysis completed successfully for classification {classification_id}")
        return JsonResponse(response_data)

    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        })
    except Exception as e:
        logger.error(f"Error analyzing image: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Error analyzing image: {str(e)}'
        })

@csrf_exempt
@require_http_methods(["POST"])
def update_classification(request):
    """Update classification result"""
    try:
        data = json.loads(request.body)
        classification_id = data.get('classification_id')
        fish_index = data.get('fish_index', 0)
        
        if not classification_id:
            return JsonResponse({
                'success': False,
                'message': 'No classification ID provided'
            })

        try:
            classification = FishClassification.objects.get(id=classification_id)
        except FishClassification.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Classification not found'
            })

        # Update fields
        new_species = data.get('species')
        new_confidence = data.get('confidence')
        new_biomass = data.get('biomass')

        if new_species:
            classification.predicted_species = new_species
        if new_confidence is not None:
            classification.classification_confidence = float(new_confidence)

        # Update specific fish in classification_data if fish_index provided
        if hasattr(classification, 'classification_data') and classification.classification_data:
            all_fish_results = classification.classification_data.get('all_fish_results', [])
            if 0 <= fish_index < len(all_fish_results):
                if new_species:
                    all_fish_results[fish_index]['predicted_class'] = new_species
                if new_confidence is not None:
                    all_fish_results[fish_index]['classification_confidence'] = float(new_confidence)
                if new_biomass:
                    all_fish_results[fish_index]['biomass'] = new_biomass
                
                classification.classification_data['all_fish_results'] = all_fish_results

        classification.save()

        return JsonResponse({
            'success': True,
            'message': 'Classification updated successfully'
        })

    except Exception as e:
        logger.error(f"Error updating classification: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Update error: {str(e)}'
        })

def classification_history(request):
    """View classification history"""
    classifications = FishClassification.objects.order_by('-upload_timestamp')[:50]
    return render(request, 'fish_app/history.html', {
        'classifications': classifications
    })

def species_list(request):
    """View fish species list"""
    species = FishSpecies.objects.all().order_by('name')
    return render(request, 'fish_app/species.html', {
        'species': species
    })

def classification_detail(request, classification_id):
    """View detailed classification result"""
    try:
        classification = FishClassification.objects.get(id=classification_id)
        return render(request, 'fish_app/detail.html', {
            'classification': classification
        })
    except FishClassification.DoesNotExist:
        return render(request, 'fish_app/404.html', status=404)

def api_statistics(request):
    """API endpoint for system statistics"""
    try:
        total_classifications = FishClassification.objects.count()
        total_species = FishSpecies.objects.count()
        
        # Most common species
        from django.db.models import Count
        species_counts = FishClassification.objects.exclude(
            predicted_species__isnull=True
        ).exclude(
            predicted_species=''
        ).values('predicted_species').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        most_common_species = [
            [item['predicted_species'], item['count']] 
            for item in species_counts
        ]
        
        # Average confidence
        from django.db.models import Avg
        avg_confidence = FishClassification.objects.aggregate(
            avg_conf=Avg('classification_confidence')
        )['avg_conf'] or 0.0

        return JsonResponse({
            'success': True,
            'total_classifications': total_classifications,
            'total_species': total_species,
            'most_common_species': most_common_species,
            'average_confidence': round(avg_confidence, 3)
        })

    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Statistics error: {str(e)}'
        })