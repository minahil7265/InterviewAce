import pytest

from interviewace import accounts


def test_signup_signin():
    uid = accounts.sign_up("student_1", "secret123")
    assert accounts.sign_in("student_1", "secret123") == uid
    assert accounts.sign_in("student_1", "wrong") is None
    with pytest.raises(ValueError):
        accounts.sign_up("student_1", "secret123")
    accounts.touch_thread(uid, "c1", "First chat")
    assert accounts.list_threads(uid)[0]["title"] == "First chat"
