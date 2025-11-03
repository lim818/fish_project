# fish_app/management/commands/test_pipeline.py
from django.core.management.base import BaseCommand
from fish_app.fish_pipeline import get_fish_pipeline

class Command(BaseCommand):
    help = 'Test the fish classification pipeline'

    def add_arguments(self, parser):
        parser.add_argument(
            '--image-path',
            type=str,
            help='Path to test image file',
        )

    def handle(self, *args, **options):
        self.stdout.write("Testing fish classification pipeline...")
        
        try:
            # Initialize pipeline
            pipeline = get_fish_pipeline()
            
            if not pipeline.models_loaded:
                self.stdout.write(
                    self.style.ERROR("❌ Failed to load models. Check model files.")
                )
                return
            
            self.stdout.write(
                self.style.SUCCESS("✅ Pipeline initialized successfully!")
            )
            
            # Test with image if provided
            image_path = options.get('image_path')
            if image_path:
                self.stdout.write(f"Testing with image: {image_path}")
                
                results = pipeline.process_image(image_path)
                
                if results and results.get('success'):
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"✅ Image processed successfully!\n"
                            f"Fish detected: {results['total_fish']}\n"
                            f"Processing time: {results['processing_time']:.2f}s"
                        )
                    )
                    
                    for i, result in enumerate(results['results']):
                        self.stdout.write(
                            f"Fish {i+1}: {result['predicted_class']} "
                            f"({result['classification_confidence']:.2%})"
                        )
                else:
                    error_msg = results.get('message', 'Unknown error') if results else 'Pipeline failed'
                    self.stdout.write(
                        self.style.ERROR(f"❌ Image processing failed: {error_msg}")
                    )
            else:
                self.stdout.write(
                    "Use --image-path to test with a specific image file"
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Pipeline test failed: {str(e)}")
            )