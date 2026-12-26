"""Protocol signing tests using documented ShineMonitor examples."""

from custom_components.eg4_ex.api import login_sign, request_sign, sha1_hex


def test_password_hash_matches_documented_example() -> None:
    assert sha1_hex("correct horse") == "2f9e53523b62abc141a2b4d6019d23cba835dbd0"


def test_login_sign_matches_inverterly_worked_example() -> None:
    suffix = (
        "&source=1&_app_client_=android&_app_id_=wifiapp.volfw.watchpower"
        "&_app_version_=1.4.6.1&lang=en_US"
    )
    sign = login_sign(
        "1700000000000",
        "correct horse",
        "authSource",
        "me@example.com",
        "bnrl_frRFjEz8Mkn",
        suffix,
    )
    assert sign == "832395bce094bf03c6f743e3b44cfb97ea6ab8fb"


def test_login_sign_encodes_spaces_in_username() -> None:
    with_space = login_sign(
        "1700000000000", "secret", "authSource", "barn owner", "bnrl_frRFjEz8Mkn"
    )
    encoded = login_sign(
        "1700000000000", "secret", "authSource", "barn%20owner", "bnrl_frRFjEz8Mkn"
    )
    assert with_space == encoded


def test_request_sign_matches_documented_example() -> None:
    sign = request_sign(
        "1700000000000",
        "0123456789abcdef",
        "feedfacefeedface",
        "&action=queryPlants&page=0&pagesize=20&i18n=en_US",
    )
    assert sign == "cbf318592d267ff81894df2b0a15f381ee44b400"
