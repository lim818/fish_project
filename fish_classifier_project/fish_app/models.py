# fish_app/models.py
from django.db import models
from django.utils import timezone
import json

class FishClassification(models.Model):
    """Model to store fish classification results"""
    
    # Image information
    uploaded_image = models.ImageField(upload_to='uploads/fish_images/')
    upload_timestamp = models.DateTimeField(default=timezone.now)
    
    # Detection results
    total_fish_detected = models.IntegerField(default=0)
    detection_confidence = models.FloatField(null=True, blank=True)
    
    # Classification results
    predicted_species = models.CharField(max_length=200, null=True, blank=True)
    classification_confidence = models.FloatField(null=True, blank=True)
    
    # Segmentation results
    segmentation_success = models.BooleanField(default=False)
    
    # Store additional data as JSON
    detection_data = models.JSONField(default=dict, blank=True)  # Bounding boxes, etc.
    classification_data = models.JSONField(default=dict, blank=True)  # Top 3 predictions, etc.
    size_estimation_data = models.JSONField(default=dict, blank=True)  # Length, width in cm
    
    # Processing information
    processing_time = models.FloatField(null=True, blank=True)  # in seconds
    model_version = models.CharField(max_length=100, default='v1.0')
    
    # User identification (optional)
    session_id = models.CharField(max_length=200, null=True, blank=True)
    
    class Meta:
        ordering = ['-upload_timestamp']
    
    def __str__(self):
        return f"Fish Classification - {self.predicted_species or 'Unknown'} - {self.upload_timestamp}"
    
    def get_top_predictions(self):
        """Get top 3 predictions from classification_data"""
        if 'top3_predictions' in self.classification_data:
            return self.classification_data['top3_predictions']
        return []
    
    def get_bounding_boxes(self):
        """Get bounding boxes from detection_data"""
        if 'bounding_boxes' in self.detection_data:
            return self.detection_data['bounding_boxes']
        return []

class FishSpecies(models.Model):
    """Model to store fish species information"""
    
    name = models.CharField(max_length=200, unique=True)
    scientific_name = models.CharField(max_length=200, blank=True)
    common_names = models.TextField(blank=True)  # Store as comma-separated values
    habitat = models.TextField(blank=True)
    average_weight = models.FloatField(null=True, blank=True)  # in kg
    max_length = models.FloatField(null=True, blank=True)  # in cm
    conservation_status = models.CharField(max_length=100, blank=True)
    
    # Additional information
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Fish Species"
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def get_common_names_list(self):
        """Return common names as a list"""
        if self.common_names:
            return [name.strip() for name in self.common_names.split(',')]
        return []

class ProcessingSession(models.Model):
    """Model to track user sessions and batch processing"""
    
    session_id = models.CharField(max_length=200, unique=True)
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(null=True, blank=True)
    total_images_processed = models.IntegerField(default=0)
    total_fish_detected = models.IntegerField(default=0)
    
    # Store session statistics
    session_stats = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"Session {self.session_id} - {self.start_time}"