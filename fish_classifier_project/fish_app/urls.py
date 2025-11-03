# fish_app/urls.py
from django.urls import path
from . import views

app_name = 'fish_app'

urlpatterns = [
    # Main pages
    path('', views.index, name='index'),
    path('history/', views.classification_history, name='history'),
    path('species/', views.species_list, name='species'),
    path('classification/<int:classification_id>/', views.classification_detail, name='detail'),
    
    # API endpoints (Corrected Paths)
    path('upload_image/', views.upload_image, name='upload_image'),
    path('analyze_image/', views.analyze_image, name='analyze_image'),
    path('update_classification/', views.update_classification, name='update_classification'),
    path('api/statistics/', views.api_statistics, name='statistics'),
]