from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings
from PIL import Image

from .models import FishClassification


class WebSmokeTests(TestCase):
    def test_upload_screen_and_statistics(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        response = self.client.get('/api/statistics/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])

    def test_upload_stores_image_and_creates_classification(self):
        image_bytes = BytesIO()
        Image.new('RGB', (4, 4), 'white').save(image_bytes, 'PNG')
        upload = SimpleUploadedFile('sample.png', image_bytes.getvalue(), 'image/png')

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            result = self.client.post('/upload_image/', {'image': upload}).json()
            self.assertTrue(result['success'])
            classification = FishClassification.objects.get(pk=result['classification_id'])
            self.assertTrue(Path(classification.uploaded_image.path).is_file())


class ModelCommandTests(SimpleTestCase):
    def test_check_models_fails_until_all_artifacts_exist(self):
        with TemporaryDirectory() as model_dir:
            files = {'classifier': Path(model_dir) / 'classifier.pth'}
            with override_settings(AI_MODEL_FILES=files):
                with self.assertRaisesMessage(CommandError, 'classifier.pth'):
                    call_command('check_models', stdout=StringIO())

                files['classifier'].touch()
                output = StringIO()
                call_command('check_models', stdout=output)
                self.assertIn('All required model files are present.', output.getvalue())

    @patch('fish_app.management.commands.test_pipeline.get_fish_pipeline')
    def test_pipeline_command_reads_the_current_result_format(self, get_pipeline):
        pipeline = get_pipeline.return_value
        pipeline.models_loaded = True
        pipeline.process_image.return_value = {
            'success': True,
            'total_fish': 1,
            'processing_time': '0.10s',
            'all_fish_results': [{'predicted_class': 'Test species', 'classification_confidence': 0.75}],
        }
        output = StringIO()
        call_command('test_pipeline', image_path='example.png', stdout=output)

        pipeline.process_image.assert_called_once_with('example.png')
        self.assertIn('Detected 1 fish in 0.10s.', output.getvalue())
        self.assertIn('Test species (75.00%)', output.getvalue())
