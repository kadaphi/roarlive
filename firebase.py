import firebase_admin
from firebase_admin import credentials, messaging
from config import settings
from typing import Optional, List
import json

class FirebaseService:
    def __init__(self):
        if not firebase_admin._apps:
            cred = credentials.Certificate(settings.FIREBASE_SERVICE_ACCOUNT)
            firebase_admin.initialize_app(cred)
    
    async def send_notification(
        self,
        token: str,
        title: str,
        body: str,
        data: Optional[dict] = None
    ):
        """Send notification to a single device"""
        try:
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body
                ),
                data={k: str(v) for k, v in (data or {}).items()},
                token=token,
                android=messaging.AndroidConfig(
                    priority="high",
                    notification=messaging.AndroidNotification(
                        icon="ic_notification",
                        color="#E63946",
                        sound="default"
                    )
                )
            )
            response = messaging.send(message)
            return {"success": True, "message_id": response}
        except Exception as e:
            print(f"Firebase error: {e}")
            return {"success": False, "error": str(e)}
    
    async def send_multicast(
        self,
        tokens: List[str],
        title: str,
        body: str,
        data: Optional[dict] = None
    ):
        """Send notification to multiple devices"""
        if not tokens:
            return {"success": True, "sent": 0}
        
        # Firebase allows max 500 tokens per multicast
        chunks = [tokens[i:i+500] for i in range(0, len(tokens), 500)]
        total_sent = 0
        
        for chunk in chunks:
            try:
                message = messaging.MulticastMessage(
                    notification=messaging.Notification(
                        title=title,
                        body=body
                    ),
                    data={k: str(v) for k, v in (data or {}).items()},
                    tokens=chunk,
                    android=messaging.AndroidConfig(
                        priority="high",
                        notification=messaging.AndroidNotification(
                            icon="ic_notification",
                            color="#E63946",
                            sound="default"
                        )
                    )
                )
                response = messaging.send_each_for_multicast(message)
                total_sent += response.success_count
            except Exception as e:
                print(f"Firebase multicast error: {e}")
        
        return {"success": True, "sent": total_sent}
    
    async def send_topic_notification(
        self,
        topic: str,
        title: str,
        body: str,
        data: Optional[dict] = None
    ):
        """Send notification to a topic (e.g. team_123)"""
        try:
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body
                ),
                data={k: str(v) for k, v in (data or {}).items()},
                topic=topic,
                android=messaging.AndroidConfig(
                    priority="high",
                    notification=messaging.AndroidNotification(
                        icon="ic_notification",
                        color="#E63946",
                        sound="default"
                    )
                )
            )
            response = messaging.send(message)
            return {"success": True, "message_id": response}
        except Exception as e:
            print(f"Firebase topic error: {e}")
            return {"success": False, "error": str(e)}
