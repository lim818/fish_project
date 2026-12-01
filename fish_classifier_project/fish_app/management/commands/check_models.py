from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Check for the local files required by the fish inference pipeline.'

    def handle(self, *args, **options):
        missing_files = []
        for component, path in settings.AI_MODEL_FILES.items():
            if not path.is_file():
                missing_files.append(f'{component}: {path.name}')
                continue
            self.stdout.write(f'{component}: {path.name}')

        if missing_files:
            raise CommandError('Missing model files: ' + ', '.join(missing_files))

        self.stdout.write(self.style.SUCCESS('All required model files are present.'))
