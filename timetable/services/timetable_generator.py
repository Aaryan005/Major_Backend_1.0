import random
from collections import defaultdict
from django.db import transaction
from timetable.models import TimetableEntry, AcademicLoad, Room


class HybridGlobalOptimizerV4:
    MAX_FACULTY_PER_DAY = 5

    def __init__(self, days_override=None, periods_override=None, lunch_override=None):
        self.days_override = days_override
        self.periods_override = periods_override
        self.lunch_override = lunch_override

    @transaction.atomic
    def generate(self):
        # 1. Clear previous auto-generated entries
        TimetableEntry.objects.filter(source="auto").delete()

        mappings = list(
            AcademicLoad.objects.select_related("faculty", "subject", "class_group")
        )

        if not mappings:
            raise Exception("No AcademicLoad data found.")

        state = _SmartState(
            mappings,
            self.days_override,
            self.periods_override,
            self.lunch_override,
            self.MAX_FACULTY_PER_DAY
        )

        # 2. Strategic Execution
        state.schedule_all_labs_rotational()
        state.schedule_theory_morning_priority()

        self._save(state)

    def _save(self, state):
        entries = []
        for key, data in state.schedule.items():
            entries.append(
                TimetableEntry(
                    class_group=data["class"],
                    faculty=data["faculty"],
                    subject=data["subject"],
                    room=data["room"],
                    day=data["day"],
                    period=data["period"],
                    batch=data["batch"],
                    is_lab=data["is_lab"],
                    source="auto"
                )
            )
        TimetableEntry.objects.bulk_create(entries)


class _SmartState:
    def __init__(self, mappings, days_override, periods_override, lunch_override, max_faculty):
        self.schedule = {}
        self.faculty_busy = set()
        self.room_busy = set()
        self.class_day_has_lab = set()
        self.faculty_day_count = defaultdict(int)

        # Track which periods a subject has already occupied this week to force variety
        # (class_id, subject_id, period) -> True
        self.subject_period_history = set()

        self.rooms = list(Room.objects.filter(is_active=True))
        self.days_override = days_override
        self.periods_override = periods_override
        self.lunch_override = lunch_override
        self.MAX_FACULTY = max_faculty
        self.mappings = mappings

    # ========================================================
    # THEORY: MORNING PRIORITY + PERIOD VARIETY
    # ========================================================

    def schedule_theory_morning_priority(self):
        theory_mappings = [m for m in self.mappings if not m.subject.is_lab]
        # Shuffle subjects so the same subject doesn't always get first pick of the "best" slots
        random.shuffle(theory_mappings)
        theory_mappings.sort(key=lambda x: x.required_load, reverse=True)

        for m in theory_mappings:
            load_to_assign = m.required_load
            working_days = self._working_days(m.class_group)

            day_list = list(range(working_days))
            random.shuffle(day_list)

            # PHASE 1: Spread 1 per day, preferring Morning, but varying the period
            for day in day_list:
                if load_to_assign <= 0: break
                if self._assign_theory_slot(m, day, morning_only=True, vary_period=True):
                    load_to_assign -= 1

            # PHASE 2: Overflow for high loads (6+ periods)
            if load_to_assign > 0:
                for _ in range(load_to_assign):
                    day_list_overflow = list(range(working_days))
                    random.shuffle(day_list_overflow)
                    for day in day_list_overflow:
                        if self._assign_theory_slot(m, day, morning_only=False, vary_period=False):
                            load_to_assign -= 1
                            break

    def _assign_theory_slot(self, m, day, morning_only=False, vary_period=True):
        cg = m.class_group
        lunch = self.lunch_override if self.lunch_override is not None else cg.lunch_period
        total_p = self._total_periods(cg)

        all_periods = list(range(1, total_p + 1))

        # Determine eligible periods
        if morning_only and lunch:
            eligible_periods = [p for p in all_periods if p < lunch]
        else:
            eligible_periods = all_periods

        # RANDOMIZATION: Shuffle periods so Math doesn't always try to be Period 1
        random.shuffle(eligible_periods)

        # VARIETY CHECK: If vary_period is True, try to avoid periods this subject
        # has already used on other days this week.
        if vary_period:
            # Sort eligible_periods so that periods NOT in history come first
            eligible_periods.sort(key=lambda p: (cg.id, m.subject.id, p) in self.subject_period_history)

        for period in eligible_periods:
            if self._is_lunch(period, cg): continue

            # Availability & Constraint Checks
            if (m.faculty.id, day, period) in self.faculty_busy: continue
            if (cg.id, day, period, 1) in self.schedule: continue
            if self._is_consecutive(cg, m.subject, day, period): continue
            if self.faculty_day_count[(m.faculty.id, day)] >= self.MAX_FACULTY: continue

            room = self._find_theory_room(day, period)
            if room:
                self._allocate(cg, m, room, day, period, batch=1, is_lab=False)
                self._allocate(cg, m, room, day, period, batch=2, is_lab=False)
                # Mark this period as used by this subject to encourage variety on the next day
                self.subject_period_history.add((cg.id, m.subject.id, period))
                return True
        return False

    def _is_consecutive(self, cg, subject, day, period):
        prev_p = (cg.id, day, period - 1, 1)
        next_p = (cg.id, day, period + 1, 1)
        if prev_p in self.schedule and self.schedule[prev_p]["subject"].id == subject.id: return True
        if next_p in self.schedule and self.schedule[next_p]["subject"].id == subject.id: return True
        return False

    # ========================================================
    # LABS: ROTATIONAL & MORNING PREFERENCE
    # ========================================================

    def schedule_all_labs_rotational(self):
        class_groups = set(m.class_group for m in self.mappings)
        for cg in class_groups:
            labs = [m for m in self.mappings if m.class_group == cg and m.subject.is_lab]
            if not labs: continue

            num_labs = len(labs)
            working_days = list(range(self._working_days(cg)))
            random.shuffle(working_days)

            assigned_slots = []
            for day in working_days:
                if len(assigned_slots) == num_labs: break

                lunch = self.lunch_override if self.lunch_override is not None else cg.lunch_period
                periods = list(range(1, self._total_periods(cg)))
                # Shuffling lab periods too so they don't always occupy 1-2
                random.shuffle(periods)
                # Still prioritize pre-lunch for labs
                periods.sort(key=lambda p: (lunch and p >= lunch))

                for period in periods:
                    if self._is_lunch(period, cg) or self._is_lunch(period + 1, cg): continue
                    if self._check_slot_availability(cg, day, period):
                        assigned_slots.append((day, period))
                        self.class_day_has_lab.add((cg.id, day))
                        break

            for i in range(len(assigned_slots)):
                day, period = assigned_slots[i]
                lab_b1 = labs[i % num_labs]
                lab_b2 = labs[(i + 1) % num_labs]
                r1 = self._find_lab_room(day, period)
                if r1: self._allocate(cg, lab_b1, r1, day, period, batch=1, is_lab=True, double=True)
                r2 = self._find_lab_room_excluding(day, period, r1)
                if r2: self._allocate(cg, lab_b2, r2, day, period, batch=2, is_lab=True, double=True)

    # ========================================================
    # HELPERS
    # ========================================================

    def _allocate(self, cg, mapping, room, day, period, batch, is_lab, double=False):
        p_list = [period, period + 1] if double else [period]
        for p in p_list:
            key = (cg.id, day, p, batch)
            self.schedule[key] = {
                "class": cg, "faculty": mapping.faculty, "subject": mapping.subject,
                "room": room, "day": day, "period": p, "batch": batch, "is_lab": is_lab
            }
            self.faculty_busy.add((mapping.faculty.id, day, p))
            self.room_busy.add((room.id, day, p))
            self.faculty_day_count[(mapping.faculty.id, day)] += 1

    def _check_slot_availability(self, cg, day, period):
        if (cg.id, day) in self.class_day_has_lab: return False
        for p in [period, period + 1]:
            if (cg.id, day, p, 1) in self.schedule or (cg.id, day, p, 2) in self.schedule:
                return False
        free_rooms = [r for r in self.rooms if r.is_lab and (r.id, day, period) not in self.room_busy and (r.id, day,
                                                                                                           period + 1) not in self.room_busy]
        return len(free_rooms) >= 2

    def _working_days(self, cg):
        return self.days_override or cg.working_days

    def _total_periods(self, cg):
        return self.periods_override or cg.periods_per_day

    def _is_lunch(self, p, cg):
        lunch = self.lunch_override if self.lunch_override is not None else cg.lunch_period
        return lunch and p == lunch

    def _find_lab_room(self, day, period):
        for r in self.rooms:
            if r.is_lab and (r.id, day, period) not in self.room_busy: return r
        return None

    def _find_lab_room_excluding(self, day, period, skip):
        for r in self.rooms:
            if r != skip and r.is_lab and (r.id, day, period) not in self.room_busy: return r
        return None

    def _find_theory_room(self, day, period):
        for r in self.rooms:
            if not r.is_lab and (r.id, day, period) not in self.room_busy: return r
        return None