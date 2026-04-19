"""
Firebase Cloud Messaging push-notification sender.

Uses the firebase-admin SDK.  Call `FcmSender.initialize(path)` once at
startup before any `send_*` call.  All send methods are no-ops if Firebase
is not configured (credentials file missing / not set in .env).
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_initialized = False


def initialize(credentials_path: str) -> None:
    """Load the Firebase service-account JSON and init the Admin SDK."""
    global _initialized
    if _initialized:
        return
    try:
        import firebase_admin
        from firebase_admin import credentials

        cred = credentials.Certificate(credentials_path)
        firebase_admin.initialize_app(cred)
        _initialized = True
        logger.info("[FCM] Firebase Admin SDK initialized.")
    except Exception as exc:
        logger.warning("[FCM] Could not initialize Firebase Admin SDK: %s", exc)


def is_ready() -> bool:
    return _initialized


async def send_to_user(
    user_id: str,
    title: str,
    body: str,
    data: dict[str, str] | None = None,
) -> bool:
    """
    Send a push notification to every registered device for `user_id`.
    Returns True if at least one message was dispatched without error.
    """
    if not _initialized:
        return False

    from app.fcm.device_store import get_tokens

    tokens = get_tokens(user_id)
    if not tokens:
        logger.debug("[FCM] No registered tokens for user_id=%s", user_id)
        return False

    try:
        from firebase_admin import messaging

        messages = [
            messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                data={k: str(v) for k, v in (data or {}).items()},
                android=messaging.AndroidConfig(
                    notification=messaging.AndroidNotification(
                        channel_id="nexus_proactive_channel",
                        icon="ic_stat_heart",
                        color="#E11D48",
                    ),
                    priority="high",
                ),
                apns=messaging.APNSConfig(
                    payload=messaging.APNSPayload(
                        aps=messaging.Aps(sound="default"),
                    ),
                ),
                token=token,
            )
            for token in tokens
        ]

        batch = messaging.BatchResponse
        response = messaging.send_each(messages)  # type: ignore[attr-defined]
        success_count = response.success_count
        logger.info(
            "[FCM] Sent to user_id=%s: %d/%d succeeded.",
            user_id,
            success_count,
            len(tokens),
        )
        return success_count > 0
    except Exception as exc:
        logger.warning("[FCM] send_to_user failed: %s", exc)
        return False
