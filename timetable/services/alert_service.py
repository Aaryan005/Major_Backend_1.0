from django.utils import timezone
from datetime import timedelta
from timetable.firebase import send_push
from timetable.models import LectureAlert  # ✅ FIXED IMPORT

ESCALATION_TIME = 5  # minutes after alert


# ---------------------------
# TRIGGER ALERT
# ---------------------------
def trigger_alert(entry, student):
    alert = LectureAlert.objects.create(
        timetable_entry=entry,
        faculty=entry.faculty,
        class_group=entry.class_group,
        triggered_by=student
    )

    send_notification_to_faculty(alert)  # ✅ now defined
    return alert


# ---------------------------
# CHECK ESCALATION
# ---------------------------
def check_escalations():
    pending_alerts = LectureAlert.objects.filter(status='PENDING')

    for alert in pending_alerts:
        if timezone.now() > alert.created_at + timedelta(minutes=ESCALATION_TIME):
            escalate_to_coordinator(alert)


# ---------------------------
# ESCALATE
# ---------------------------
def escalate_to_coordinator(alert):
    alert.status = 'ESCALATED'
    alert.escalated_at = timezone.now()
    alert.save()

    send_notification_to_coordinator(alert)


# ---------------------------
# MOCK NOTIFICATIONS (IMPORTANT)
# ---------------------------

def send_notification_to_coordinator(alert):
    coordinator = alert.class_group.coordinator

    if coordinator and coordinator.fcm_token:
        send_push(
            coordinator.fcm_token,
            "Escalation Alert ⚠️",
            f"No response from faculty for {alert.class_group}",
            data={
                "alert_id": str(alert.id),
                "type": "ESCALATION"
            }
        )


def send_notification_to_faculty(alert):
    token = alert.faculty.fcm_token

    if token:
        send_push(
            token,
            "Class Alert 🚨",
            f"You are late for {alert.class_group}",
            data={
                "alert_id": str(alert.id),  # 🔥 CRITICAL
                "type": "FACULTY_ALERT"
            }
        )