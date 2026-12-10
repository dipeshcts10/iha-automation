import re

from utils.otp_provider import BY_ID_PATH, LIST_PATH, OTP_CONFIG_NAME, OTP_PATTERN, _find_list


def test_debug_new_otp_email(message_center_api):
    response = message_center_api.get(LIST_PATH, params={
        "perPage": 5, "page": 1, "email_configuration_name": OTP_CONFIG_NAME,
    })
    newest_id = max(item["id"] for item in _find_list(response.json()))
    data = message_center_api.get(BY_ID_PATH.format(id=newest_id)).json()["data"]
    html = data["contentTemplate"]

    print("\nNewest OTP email id:", newest_id)
    print("Our pattern finds:", OTP_PATTERN.search(html))

    # Show the text without HTML tags, so we can see where the code is
    text = re.sub(r"<style.*?</style>|<[^>]+>", " ", html, flags=re.S)
    print("Email text:", " ".join(text.split()))