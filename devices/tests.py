from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


def make_device(device_id='NP-TEST-001', **overrides):
	values = {
		'device_name': 'Test Core Router',
		'device_type': Device.DeviceType.ROUTER,
		'ip_address': '10.0.0.1',
		'location': 'Chennai',
	}
	values.update(overrides)
	return Device.objects.create(device_id=device_id, **values)


class DeviceModelAdminTests(TestCase):
	def test_defaults_uniqueness_and_string_representation(self):
		device = make_device()
		self.assertEqual(device.status, Device.Status.ONLINE)
		self.assertEqual(str(device), 'NP-TEST-001 - Test Core Router')
		with self.assertRaises(IntegrityError):
			with transaction.atomic():
				make_device(device_id='NP-TEST-001', ip_address='10.0.0.2')

	def test_admin_registration_and_configuration(self):
		self.assertIn(Device, admin.site._registry)
		device_admin = admin.site._registry[Device]
		self.assertIsInstance(device_admin, DeviceAdmin)
		self.assertEqual(device_admin.list_display, (
			'device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location',
		))
		self.assertEqual(device_admin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(device_admin.list_filter, ('device_type', 'status'))
		self.assertEqual(device_admin.ordering, ('device_id',))

	def test_admin_search_filters_and_add_form(self):
		call_command('seed_devices')
		user = get_user_model().objects.create_superuser(
			username='test-admin', email='test-admin@example.com', password='test-only-password'
		)
		self.client.force_login(user)

		response = self.client.get(reverse('admin:devices_device_changelist'), {
			'q': 'NP-SV-003',
			'device_type__exact': Device.DeviceType.SERVER,
			'status__exact': Device.Status.OFFLINE,
		})
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'NP-SV-003')
		self.assertNotContains(response, 'NP-SV-002')
		self.assertEqual(
			self.client.get(reverse('admin:devices_device_add')).status_code,
			200,
		)


class DashboardInventoryTests(TestCase):
	def test_dashboard_counts_come_from_database(self):
		make_device(device_id='NP-TEST-001')
		make_device(device_id='NP-TEST-002', status=Device.Status.OFFLINE)
		make_device(device_id='NP-TEST-003', location='Mumbai')
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['totals'], {
			'total': 3, 'online': 2, 'offline': 1, 'locations': 2,
		})
		self.assertEqual(response.context['device_types'], [
			{'name': 'Router', 'count': 3},
			{'name': 'Switch', 'count': 0},
			{'name': 'Server', 'count': 0},
		])

	def test_inventory_lists_devices_and_admin_add_link(self):
		make_device()
		response = self.client.get(reverse('devices:list'))
		self.assertContains(response, 'NP-TEST-001')
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_matches_name_id_ip_or_location(self):
		make_device(device_id='NP-TEST-001', device_name='North Router', ip_address='10.0.0.11')
		make_device(device_id='NP-TEST-002', device_name='South Switch', ip_address='10.0.0.22', location='Mumbai')
		for query in ('North', 'NP-TEST-001', '10.0.0.11', 'Chennai'):
			with self.subTest(query=query):
				response = self.client.get(reverse('devices:list'), {'q': query})
				self.assertContains(response, 'NP-TEST-001')
				self.assertNotContains(response, 'NP-TEST-002')

	def test_type_and_status_filters_can_be_combined(self):
		make_device(device_id='NP-TEST-001', device_type=Device.DeviceType.ROUTER)
		make_device(device_id='NP-TEST-002', device_type=Device.DeviceType.SWITCH)
		make_device(device_id='NP-TEST-003', device_type=Device.DeviceType.ROUTER, status=Device.Status.OFFLINE)
		response = self.client.get(reverse('devices:list'), {
			'device_type': Device.DeviceType.ROUTER,
			'status': Device.Status.ONLINE,
		})
		self.assertContains(response, 'NP-TEST-001')
		self.assertNotContains(response, 'NP-TEST-002')
		self.assertNotContains(response, 'NP-TEST-003')

	def test_empty_state_is_shown(self):
		dashboard_response = self.client.get(reverse('devices:dashboard'))
		inventory_response = self.client.get(reverse('devices:list'))
		self.assertContains(dashboard_response, 'No devices registered')
		self.assertContains(inventory_response, 'Your inventory is empty')


class SeedDevicesTests(TestCase):
	def seed(self):
		output = StringIO()
		call_command('seed_devices', stdout=output)
		return output.getvalue()

	def test_seed_creates_expected_data_and_is_idempotent(self):
		first_output = self.seed()
		self.assertIn('created=15, existing=0, current_total=15', first_output)
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		self.assertEqual(Device.objects.values('device_type').distinct().count(), 3)

		second_output = self.seed()
		self.assertIn('created=0, existing=15, current_total=15', second_output)
		self.assertEqual(Device.objects.count(), 15)

	def test_seed_preserves_existing_learner_record(self):
		existing = make_device(
			device_id='NP-RT-001',
			device_name='Learner-owned router',
			ip_address='10.99.0.1',
			location='Learner lab',
		)
		output = self.seed()
		existing.refresh_from_db()
		self.assertEqual(existing.device_name, 'Learner-owned router')
		self.assertEqual(existing.ip_address, '10.99.0.1')
		self.assertEqual(existing.location, 'Learner lab')
		self.assertIn('created=14, existing=1, current_total=15', output)

	def test_seeded_data_supports_orm_filters(self):
		self.seed()
		self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.ROUTER).count(), 5)
		self.assertEqual(Device.objects.filter(location='Chennai').count(), 3)
		self.assertEqual(Device.objects.filter(device_name__icontains='server').count(), 5)
