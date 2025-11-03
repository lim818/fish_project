# fish_app/management/commands/populate_fish_species.py
from django.core.management.base import BaseCommand
from fish_app.models import FishSpecies

class Command(BaseCommand):
    help = 'Populate the database with fish species data'

    def handle(self, *args, **options):
        fish_species_data = [
            {
                'name': 'Epinephelus (kerapu)',
                'scientific_name': 'Epinephelus spp.',
                'common_names': 'Grouper, Kerapu',
                'habitat': 'Coral reefs, rocky bottoms, depth 10-200m',
                'average_weight': 5.0,
                'max_length': 120.0,
                'conservation_status': 'Vulnerable',
                'description': 'Large predatory fish found in tropical and subtropical waters.'
            },
            {
                'name': 'Lutjanus campechanus (kakap merah)',
                'scientific_name': 'Lutjanus campechanus',
                'common_names': 'Red snapper, Kakap merah',
                'habitat': 'Continental shelf, depth 10-190m',
                'average_weight': 3.5,
                'max_length': 100.0,
                'conservation_status': 'Near Threatened',
                'description': 'Popular commercial fish with distinctive red coloration.'
            },
            {
                'name': 'Pampus argenteus (bawal putih)',
                'scientific_name': 'Pampus argenteus',
                'common_names': 'Silver pomfret, Bawal putih',
                'habitat': 'Coastal waters, depth 5-100m',
                'average_weight': 1.5,
                'max_length': 60.0,
                'conservation_status': 'Least Concern',
                'description': 'Highly valued food fish with silver appearance.'
            },
            {
                'name': 'Pangasius hypophthalmus (patin)',
                'scientific_name': 'Pangasius hypophthalmus',
                'common_names': 'Striped catfish, Patin, Swai',
                'habitat': 'Freshwater rivers and aquaculture',
                'average_weight': 2.0,
                'max_length': 130.0,
                'conservation_status': 'Least Concern',
                'description': 'Important aquaculture species native to Southeast Asia.'
            },
            {
                'name': 'Parastromateus niger (bawal hitam)',
                'scientific_name': 'Parastromateus niger',
                'common_names': 'Black pomfret, Bawal hitam',
                'habitat': 'Coastal and offshore waters, depth 15-100m',
                'average_weight': 2.5,
                'max_length': 75.0,
                'conservation_status': 'Least Concern',
                'description': 'Commercial fish species with dark coloration.'
            },
            {
                'name': 'Selar crumenophthalmus (kembung)',
                'scientific_name': 'Selar crumenophthalmus',
                'common_names': 'Big-eye scad, Kembung, Goggle-eye',
                'habitat': 'Pelagic waters, surface to 170m depth',
                'average_weight': 0.3,
                'max_length': 30.0,
                'conservation_status': 'Least Concern',
                'description': 'Small schooling fish important for local fisheries.'
            },
            {
                'name': 'Selar crumenophthalmus (selar)',
                'scientific_name': 'Selar crumenophthalmus',
                'common_names': 'Big-eye scad, Selar',
                'habitat': 'Coastal and pelagic waters',
                'average_weight': 0.25,
                'max_length': 25.0,
                'conservation_status': 'Least Concern',
                'description': 'Regional variant of big-eye scad.'
            },
            {
                'name': 'Trachinotus blochii (bawal emas)',
                'scientific_name': 'Trachinotus blochii',
                'common_names': 'Snubnose pompano, Bawal emas, Golden pomfret',
                'habitat': 'Coastal waters, sandy bottoms, depth 10-100m',
                'average_weight': 3.0,
                'max_length': 110.0,
                'conservation_status': 'Least Concern',
                'description': 'Prized food fish with golden appearance.'
            }
        ]

        created_count = 0
        updated_count = 0

        for species_data in fish_species_data:
            species, created = FishSpecies.objects.get_or_create(
                name=species_data['name'],
                defaults=species_data
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created: {species.name}')
                )
            else:
                # Update existing species with new data
                for key, value in species_data.items():
                    setattr(species, key, value)
                species.save()
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Updated: {species.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\nSummary:\n'
                f'Created: {created_count} species\n'
                f'Updated: {updated_count} species\n'
                f'Total in database: {FishSpecies.objects.count()} species'
            )
        )