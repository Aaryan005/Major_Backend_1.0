from django.core.management.base import BaseCommand
from timetable.models import (
    ClassGroup,
    Room,
    TimetableEntry,
    Subject,
)

from django.db import transaction


class Command(BaseCommand):
    help = "Auto-allocate rooms for a given day and slot."

    def add_arguments(self, parser):
        parser.add_argument('--day', type=str, required=True)
        parser.add_argument('--slot', type=int, required=True)
        parser.add_argument('--class-ids', nargs='*', type=int)

    def handle(self, *args, **options):
        day = options['day']
        slot = options['slot']
        class_ids = options.get('class_ids')

        qs = ClassGroup.objects.all()
        if class_ids:
            qs = qs.filter(id__in=class_ids)

        classes = list(qs.order_by('-strength'))
        rooms = list(Room.objects.all().order_by('capacity'))

        allocated_room_ids = set(
            TimetableEntry.objects.filter(day=day, slot=slot)
            .exclude(room__isnull=True)
            .values_list('room_id', flat=True)
        )

        available_rooms = [r for r in rooms if r.id not in allocated_room_ids]

        results = []

        with transaction.atomic():
            for c in classes:
                chosen = None
                for r in available_rooms:
                    if r.capacity >= c.strength:
                        chosen = r
                        break

                if chosen:
                    available_rooms.remove(chosen)
                    entry, created = TimetableEntry.objects.get_or_create(
                        class_group=c,
                        day=day,
                        slot=slot,
                        defaults={
                            'subject': Subject.objects.first(),
                            'teacher': None,
                            'room': chosen
                        }
                    )
                    if not created:
                        entry.room = chosen
                        entry.save()

                    results.append((c.name, chosen.name))
                else:
                    results.append((c.name, None))

        for r in results:
            self.stdout.write(str(r))
