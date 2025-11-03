# fish_app/management/commands/check_models.py
from django.core.management.base import BaseCommand
from django.conf import settings
import os

class Command(BaseCommand):
    help = 'Check if AI model files exist and are accessible'

    def handle(self, *args, **options):
        models_to_check = [
            ('YOLOv11 Detection', 'best(detection).pt'),
            ('FPN-ResNet101 Segmentation', 'best_model(segmentationDONEFINAL).pth'),
            ('ResNet50 Classification', 'fish_classifier_resnet50.pth')
        ]

        models_dir = os.path.join(settings.BASE_DIR, 'models')
        
        self.stdout.write(f"Checking models directory: {models_dir}")
        
        if not os.path.exists(models_dir):
            self.stdout.write(
                self.style.ERROR(f"Models directory does not exist: {models_dir}")
            )
            self.stdout.write("Please create the directory and add your model files.")
            return

        all_models_present = True
        
        for model_name, filename in models_to_check:
            model_path = os.path.join(models_dir, filename)
            
            if os.path.exists(model_path):
                file_size = os.path.getsize(model_path)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✓ {model_name}: {filename} ({file_size / (1024*1024):.1f} MB)"
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f"❌ {model_name}: {filename} - NOT FOUND")
                )
                all_models_present = False

        if all_models_present:
            self.stdout.write(
                self.style.SUCCESS("\n✅ All model files are present!")
            )
        else:
            self.stdout.write(
                self.style.ERROR(
                    "\n⚠️  Some model files are missing. "
                    "Please ensure all model files are in the models/ directory."
                )
            )