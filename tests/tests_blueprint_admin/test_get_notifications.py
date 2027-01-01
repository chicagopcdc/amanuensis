from datetime import datetime, timedelta

import pytest

from amanuensis.models import Notification, NotificationLog


@pytest.fixture(scope="module", autouse=True)
def s3():
    """Override conftest s3; notification tests do not use AWS."""
    yield None


@pytest.fixture(scope="module")
def notifications(session, register_user):
    user_id, _ = register_user(email=f"user@{__name__}.com", name=__name__)
    expiration_date = datetime.now() + timedelta(hours=1)
    seen_log = NotificationLog(message=f"{__name__} seen", expiration_date=expiration_date)
    unseen_log = NotificationLog(message=f"{__name__} unseen", expiration_date=expiration_date)
    session.add_all([seen_log, unseen_log])
    session.flush()
    session.add_all(
        [
            Notification(user_id=user_id, notification_log_id=seen_log.id, seen=True),
            Notification(user_id=user_id, notification_log_id=unseen_log.id, seen=False),
        ]
    )
    session.commit()
    return {"user_id": user_id, "seen": seen_log.id, "unseen": unseen_log.id}


@pytest.mark.parametrize(
    "query, expected",
    [
        ("", {"seen", "unseen"}),
        ("&seen=true", {"seen"}),
        ("&seen=True", {"seen"}),
        ("&seen=1", {"seen"}),
        ("&seen=false", {"unseen"}),
        ("&seen=False", {"unseen"}),
        ("&seen=0", {"unseen"}),
    ],
)
def test_get_notifications_filters_by_seen(client, login, admin_user, notifications, query, expected):
    admin_id, admin_email = admin_user
    login(admin_id, admin_email)

    response = client.get(
        f"/admin/notifications?user_id={notifications['user_id']}{query}",
        headers={"Authorization": f"bearer {admin_id}"},
    )

    assert response.status_code == 200
    assert {n["notification_log_id"] for n in response.json} == {
        notifications[name] for name in expected
    }
