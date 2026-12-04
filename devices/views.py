from django.db.models import Count, Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
	totals = Device.objects.aggregate(
		total=Count('pk'),
		online=Count('pk', filter=Q(status=Device.Status.ONLINE)),
		offline=Count('pk', filter=Q(status=Device.Status.OFFLINE)),
		locations=Count('location', distinct=True),
	)
	type_counts = {value: 0 for value, _ in Device.DeviceType.choices}
	for item in Device.objects.values('device_type').annotate(total=Count('pk')):
		type_counts[item['device_type']] = item['total']

	return render(request, 'devices/dashboard.html', {
		'totals': totals,
		'device_types': [
			{'name': label, 'count': type_counts[value]}
			for value, label in Device.DeviceType.choices
		],
		'recent_devices': Device.objects.all()[:5],
	})


def device_list(request):
	search = request.GET.get('q', '').strip()
	device_type = request.GET.get('device_type', '').strip()
	status = request.GET.get('status', '').strip()
	devices = Device.objects.all()

	if search:
		devices = devices.filter(
			Q(device_name__icontains=search)
			| Q(device_id__icontains=search)
			| Q(ip_address__icontains=search)
			| Q(location__icontains=search)
		)
	if device_type in Device.DeviceType.values:
		devices = devices.filter(device_type=device_type)
	else:
		device_type = ''
	if status in Device.Status.values:
		devices = devices.filter(status=status)
	else:
		status = ''

	return render(request, 'devices/device_list.html', {
		'devices': devices,
		'search': search,
		'selected_type': device_type,
		'selected_status': status,
		'device_types': Device.DeviceType.choices,
		'statuses': Device.Status.choices,
	})
