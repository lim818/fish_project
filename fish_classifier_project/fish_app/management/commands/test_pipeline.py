from django.core.management.base import BaseCommand, CommandError

from fish_app.fish_pipeline import get_fish_pipeline


class Command(BaseCommand):
    help = 'Load the fish pipeline and optionally process one image.'

    def add_arguments(self, parser):
        parser.add_argument('--image-path', help='Path to a local image file.')

    def handle(self, *args, **options):
        pipeline = get_fish_pipeline()
        if not pipeline.models_loaded:
            raise CommandError('Could not load the models. Run manage.py check_models first.')

        image_path = options['image_path']
        if not image_path:
            self.stdout.write(self.style.SUCCESS('Pipeline initialized successfully.'))
            return

        result = pipeline.process_image(image_path)
        if not result.get('success'):
            raise CommandError(result.get('message', 'Image processing failed.'))

        self.stdout.write(f"Detected {result['total_fish']} fish in {result['processing_time']}.")
        for index, fish in enumerate(result['all_fish_results'], start=1):
            self.stdout.write(
                f"Fish {index}: {fish['predicted_class']} ({fish['classification_confidence']:.2%})"
            )
