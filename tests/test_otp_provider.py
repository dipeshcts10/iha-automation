from datetime import datetime, timedelta, timezone


def test_can_read_latest_otp(otp_provider):
    # Look back 1 day so it finds the OTP email that's already there
    code = otp_provider.get_code(datetime.now(timezone.utc) - timedelta(days=1))
    print("OTP found:", code)
    assert code.isdigit()