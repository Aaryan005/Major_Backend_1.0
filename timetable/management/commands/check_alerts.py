from django.core.management.base import BaseCommand
from timetable.services.alert_service import check_escalations


class Command(BaseCommand):
    help = 'Check and escalate lecture alerts'

    def handle(self, *args, **kwargs):
        check_escalations()
        self.stdout.write(self.style.SUCCESS('Checked alerts'))