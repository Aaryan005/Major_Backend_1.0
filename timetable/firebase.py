import firebase_admin
from firebase_admin import credentials, messaging

# 🔥 Initialize Firebase ONLY ONCE
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")  # 🔥 file in root
    firebase_admin.initialize_app(cred)


def send_push(token, title, body, data=None):
    message = messaging.Message(
        notification=messaging.Notification(
            title=title,
            body=body,
        ),
        data=data or {},  # 🔥 important
        token=token,
    )

    messaging.send(message)