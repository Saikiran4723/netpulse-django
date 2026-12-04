from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = [
    ('NP-RT-001', 'Chennai Core Router', 'Router', '10.10.1.1', 'Online', 'Chennai'),
    ('NP-RT-002', 'Bengaluru Edge Router', 'Router', '10.20.1.1', 'Online', 'Bengaluru'),
    ('NP-RT-003', 'Hyderabad Branch Router', 'Router', '10.30.1.1', 'Offline', 'Hyderabad'),
    ('NP-RT-004', 'Coimbatore WAN Router', 'Router', '10.40.1.1', 'Online', 'Coimbatore'),
    ('NP-RT-005', 'Mumbai Gateway Router', 'Router', '10.50.1.1', 'Online', 'Mumbai'),
    ('NP-SW-001', 'Chennai Distribution Switch', 'Switch', '10.10.2.10', 'Online', 'Chennai'),
    ('NP-SW-002', 'Bengaluru Access Switch', 'Switch', '10.20.2.10', 'Offline', 'Bengaluru'),
    ('NP-SW-003', 'Hyderabad Core Switch', 'Switch', '10.30.2.10', 'Online', 'Hyderabad'),
    ('NP-SW-004', 'Coimbatore Floor Switch', 'Switch', '10.40.2.10', 'Online', 'Coimbatore'),
    ('NP-SW-005', 'Mumbai Aggregation Switch', 'Switch', '10.50.2.10', 'Online', 'Mumbai'),
    ('NP-SV-001', 'Chennai Monitoring Server', 'Server', '10.10.3.20', 'Online', 'Chennai'),
    ('NP-SV-002', 'Bengaluru Application Server', 'Server', '10.20.3.20', 'Online', 'Bengaluru'),
    ('NP-SV-003', 'Hyderabad Backup Server', 'Server', '10.30.3.20', 'Offline', 'Hyderabad'),
    ('NP-SV-004', 'Coimbatore Database Server', 'Server', '10.40.3.20', 'Online', 'Coimbatore'),
    ('NP-SV-005', 'Mumbai Logging Server', 'Server', '10.50.3.20', 'Offline', 'Mumbai'),
]


class Command(BaseCommand):
    help = 'Create the NetPulse sample devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for device_id, name, device_type, ip_address, status, location in SEED_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    'device_name': name,
                    'device_type': device_type,
                    'ip_address': ip_address,
                    'status': status,
                    'location': location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Seed complete: created={created_count}, existing={existing_count}, '
            f'current_total={Device.objects.count()}'
        ))