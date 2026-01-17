from django.core.management.base import BaseCommand
from timetable.services.timetable_generator import TimetableGenerator


class Command(BaseCommand):
    help = "Generate timetable using automatic allocation algorithm"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=5)
        parser.add_argument("--periods", type=int, default=6)

    def handle(self, *args, **options):
        days = options["days"]
        periods = options["periods"]

        generator = TimetableGenerator(
            days=days,
            periods_per_day=periods
        )
        generator.generate()

        self.stdout.write(
            self.style.SUCCESS(
                f"Timetable generated successfully "
                f"({days} days × {periods} periods)"
            )
        )
