# fish_app/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import FishClassification, FishSpecies, ProcessingSession

@admin.register(FishClassification)
class FishClassificationAdmin(admin.ModelAdmin):
    list_display = [
        'id', 
        'predicted_species', 
        'classification_confidence', 
        'total_fish_detected',
        'upload_timestamp',
        'image_thumbnail',
        'segmentation_success'
    ]
    list_filter = [
        'predicted_species', 
        'segmentation_success', 
        'upload_timestamp',
        'model_version'
    ]
    search_fields = ['predicted_species', 'session_id']
    readonly_fields = [
        'upload_timestamp', 
        'processing_time', 
        'detection_data', 
        'classification_data',
        'image_preview'
    ]
    
    fieldsets = (
        ('Image Information', {
            'fields': ('uploaded_image', 'image_preview', 'upload_timestamp', 'session_id')
        }),
        ('Detection Results', {
            'fields': ('total_fish_detected', 'detection_confidence', 'detection_data')
        }),
        ('Classification Results', {
            'fields': ('predicted_species', 'classification_confidence', 'classification_data')
        }),
        ('Segmentation Results', {
            'fields': ('segmentation_success',)
        }),
        ('Processing Information', {
            'fields': ('processing_time', 'model_version')
        }),
    )
    
    def image_thumbnail(self, obj):
        if obj.uploaded_image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 5px;" />',
                obj.uploaded_image.url
            )
        return "No Image"
    image_thumbnail.short_description = "Thumbnail"
    
    def image_preview(self, obj):
        if obj.uploaded_image:
            return format_html(
                '<img src="{}" width="300" style="max-height: 200px; object-fit: contain;" />',
                obj.uploaded_image.url
            )
        return "No Image"
    image_preview.short_description = "Image Preview"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related()

@admin.register(FishSpecies)
class FishSpeciesAdmin(admin.ModelAdmin):
    list_display = [
        'name', 
        'scientific_name', 
        'average_weight', 
        'max_length',
        'conservation_status',
        'created_at'
    ]
    list_filter = ['conservation_status', 'created_at']
    search_fields = ['name', 'scientific_name', 'common_names']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'scientific_name', 'common_names')
        }),
        ('Physical Characteristics', {
            'fields': ('average_weight', 'max_length')
        }),
        ('Habitat & Conservation', {
            'fields': ('habitat', 'conservation_status', 'description')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(ProcessingSession)
class ProcessingSessionAdmin(admin.ModelAdmin):
    list_display = [
        'session_id', 
        'start_time', 
        'end_time',
        'total_images_processed',
        'total_fish_detected',
        'session_duration'
    ]
    list_filter = ['start_time', 'end_time']
    search_fields = ['session_id']
    readonly_fields = ['start_time', 'session_stats', 'session_duration']
    
    def session_duration(self, obj):
        if obj.end_time and obj.start_time:
            duration = obj.end_time - obj.start_time
            return f"{duration.total_seconds():.1f} seconds"
        return "Ongoing"
    session_duration.short_description = "Duration"

# Customize admin site headers
admin.site.site_header = "Fish Classification Admin"
admin.site.site_title = "Fish Classification"
admin.site.index_title = "Welcome to Fish Classification Administration"