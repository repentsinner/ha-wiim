"""Tests for the pure LinkPlay command-building logic.

Vectors mirror the byte-for-byte commands verified against real WiiM firmware
(Linkplay.5.2.x). Device identifiers here are synthetic.
"""

import commands


class TestEncodeParam:
    """Java URLEncoder.encode(s, "UTF-8") equivalence."""

    def test_space_becomes_plus(self):
        assert commands.encode_param(" ") == "+"

    def test_reserved_json_punctuation(self):
        assert commands.encode_param("{") == "%7B"
        assert commands.encode_param("}") == "%7D"
        assert commands.encode_param('"') == "%22"
        assert commands.encode_param(":") == "%3A"
        assert commands.encode_param(",") == "%2C"

    def test_unreserved_pass_through(self):
        # Java keeps letters, digits, and * - _ . literal.
        assert commands.encode_param("azAZ09*-._") == "azAZ09*-._"

    def test_dotted_ip_is_literal(self):
        assert commands.encode_param("192.168.0.9") == "192.168.0.9"

    def test_tilde_and_slash_are_encoded(self):
        # Java URLEncoder encodes ~ and / (unlike RFC 3986 unreserved).
        assert commands.encode_param("~") == "%7E"
        assert commands.encode_param("/") == "%2F"

    def test_utf8_multibyte(self):
        assert commands.encode_param("é") == "%C3%A9"


class TestNormalizeUuid:
    def test_empty(self):
        assert commands.normalize_uuid("") == ""

    def test_24_char_passthrough(self):
        u = "0123456789ABCDEF01234567"
        assert commands.normalize_uuid(u) == u

    def test_longer_truncates_to_24(self):
        assert commands.normalize_uuid("0123456789ABCDEF0123456789AB") == "0123456789ABCDEF01234567"

    def test_uuid_prefixed_form_is_stripped(self):
        src = "uuid:0123-4567-89AB-CDEF-0123-4567"
        assert commands.normalize_uuid(src) == "0123456789ABCDEF01234567"


class TestSubwooferCommands:
    SUB_UUID = "FEDCBA9876543210FEDCBA98"
    MAIN_IP = "10.0.0.9"
    MAIN_NAME = "Living Room"
    MAIN_UUID = "0123456789ABCDEF01234567"

    def test_pair_command_sent_to_sub_carries_main_json(self):
        # subwooferPair is sent to the SUB; the JSON describes the MAIN.
        # Gson field order: ip, name, type, uuid; compact (no spaces).
        expected = (
            "multiroom:subwooferPair:"
            "%7B%22ip%22%3A%2210.0.0.9%22"
            "%2C%22name%22%3A%22Living+Room%22"
            "%2C%22type%22%3A%22wireless%22"
            "%2C%22uuid%22%3A%220123456789ABCDEF01234567%22%7D"
        )
        assert (
            commands.pair_command(self.MAIN_IP, self.MAIN_NAME, self.MAIN_UUID)
            == expected
        )

    def test_forget_command_sent_to_main_carries_sub_uuid(self):
        # subwooferForget is sent to the MAIN; argument is {"uuid": "<sub>"}
        # with a space after the colon (the app's String.format, not Gson).
        expected = (
            "multiroom:subwooferForget:"
            "%7B%22uuid%22%3A+%22FEDCBA9876543210FEDCBA98%22%7D"
        )
        assert commands.forget_command(self.SUB_UUID) == expected

    def test_get_pair_info_command(self):
        assert commands.get_pair_info_command() == "multiroom:subwooferGetPairInfo"


class TestLpfCommands:
    def test_get_lpf(self):
        assert commands.get_lpf_command() == "getSubLPF"

    def test_set_lpf_field_value(self):
        assert commands.set_lpf_command("cross", 80) == "setSubLPF:cross:80"
        assert commands.set_lpf_command("level", -3) == "setSubLPF:level:-3"


class TestCommandUrl:
    def test_https_httpapi_url(self):
        assert (
            commands.command_url("10.0.0.5", "multiroom:subwooferGetPairInfo")
            == "https://10.0.0.5/httpapi.asp?command=multiroom:subwooferGetPairInfo"
        )
