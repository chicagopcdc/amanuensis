from datetime import datetime, timedelta

import pytest

from amanuensis.models import Notification, NotificationLog


@pytest.fixture(scope="module", autouse=True)
def s3():
    """Override conftest s3; notification tests do not use AWS."""
    yield None


@pytest.fixture(scope="module")
def notification_log(session):
    log = NotificationLog(
        message=f"{__name__} message", expiration_date=datetime.now() - timedelta(days=1)
    )
    session.add(log)
    session.commit()
    return log


def _get_history(client, user_id):
    response = client.get("/notifications/all", headers={"Authorization": f"bearer {user_id}"})
    assert response.status_code == 200
    return [log["id"] for log in response.json]


def test_user_without_notifications_has_an_empty_history(
    client, login, register_user, notification_log
):
    user_id, user_email = register_user(email=f"new_user@{__name__}.com", name="new_user")
    login(user_id, user_email)

    assert _get_history(client, user_id) == []


def test_history_lists_only_the_notifications_sent_to_the_user(
    session, client, login, register_user, notification_log
):
    other_log = NotificationLog(
        message=f"{__name__} other message", expiration_date=datetime.now() + timedelta(days=1)
    )
    session.add(other_log)
    user_id, user_email = register_user(email=f"user@{__name__}.com", name="user")
    session.add(Notification(user_id=user_id, notification_log_id=notification_log.id))
    session.commit()
    login(user_id, user_email)

    assert _get_history(client, user_id) == [notification_log.id]
