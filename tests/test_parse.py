"""Tests for the decoded-response interpreters.

The ``wiim`` library's endpoint performs each HTTP request and JSON decode;
these functions take the dict it returns and pull out the subwoofer domain
values. Vectors are the real firmware (Linkplay.5.2.x) response shapes,
decoded with ``json.loads`` the way the endpoint decodes them, so the
recorded shapes stay the source of truth. Device identifiers are synthetic.
"""

import json

import parse

SUB_UUID = "FEDCBA9876543210FEDCBA98"
MAIN_UUID = "0123456789ABCDEF01234567"


def _decode(text: str) -> dict:
    """Returns the firmware body decoded as the endpoint returns it."""
    return json.loads(text)


class TestParseStatusEx:
    def test_reads_uuid_and_name(self):
        data = _decode(
            '{"uuid":"0123456789ABCDEF01234567","DeviceName":"Living Room",'
            '"firmware":"Linkplay.5.2.804553"}'
        )
        assert parse.parse_status_ex(data) == {
            "uuid": MAIN_UUID,
            "name": "Living Room",
        }

    def test_missing_fields_are_none(self):
        assert parse.parse_status_ex({}) == {"uuid": None, "name": None}


class TestParsePairOwner:
    def test_owner_when_sub_uuid_present(self):
        data = _decode(
            '{"subwoofer":[{"uuid":"FEDCBA9876543210FEDCBA98","state":"paired"}]}'
        )
        assert parse.is_paired_to(data, SUB_UUID) is True

    def test_case_insensitive_match(self):
        data = _decode('{"uuid":"fedcba9876543210fedcba98"}')
        assert parse.is_paired_to(data, SUB_UUID) is True

    def test_not_owner_when_absent(self):
        assert parse.is_paired_to(_decode('{"subwoofer":[]}'), SUB_UUID) is False

    def test_empty_object_is_not_owner(self):
        assert parse.is_paired_to({}, SUB_UUID) is False

    def test_blank_uuid_never_matches(self):
        data = _decode('{"uuid":"FEDCBA9876543210FEDCBA98"}')
        assert parse.is_paired_to(data, "") is False

    def test_full_entry_shape_from_firmware(self):
        # The owning main lists the sub with name/uuid/key/type/online/disable.
        # Ownership is found wherever the UUID sits, not at a fixed key path.
        data = _decode(
            '{ "subwoofer": [ { "name": "Test Sub", '
            '"uuid": "FEDCBA9876543210FEDCBA98", "key": "aKZrJGkd", '
            '"type": "wireless", "online": 1, "disable": 0 } ] }'
        )
        assert parse.is_paired_to(data, SUB_UUID) is True

    def test_empty_list_is_not_owner(self):
        assert parse.is_paired_to(_decode('{ "subwoofer": [ ] }'), SUB_UUID) is False


class TestParseLpf:
    def test_reads_dsp_fields_as_ints(self):
        data = _decode(
            '{"status":"1","cross":"80","phase":"0","level":"-3",'
            '"main_filter":"0","sub_filter":"0","sub_delay":"5"}'
        )
        assert parse.parse_lpf(data) == {
            "status": 1,
            "cross": 80,
            "phase": 0,
            "level": -3,
            "main_filter": 0,
            "sub_filter": 0,
            "sub_delay": 5,
        }

    def test_partial_response_keeps_present_fields(self):
        assert parse.parse_lpf(_decode('{"cross":"90"}')) == {"cross": 90}

    def test_non_numeric_value_is_dropped(self):
        assert parse.parse_lpf(_decode('{"cross":"on","level":"-2"}')) == {"level": -2}

    def test_firmware_shape_floats_and_extra_fields(self):
        # The firmware sends the DSP values as floats and mixes in fields the
        # entities ignore. Known fields coerce to int; the rest are dropped.
        data = _decode(
            '{"status":1,"delay_main_sub":"1.0","plugged":1,"output_mode":1,'
            '"cross":180.000000,"phase":0.000000,"level":0.000000,"mix_sub":1,'
            '"main_filter":0,"sub_filter":1,"sub_delay":0.000000,"linein_delay":30.00}'
        )
        assert parse.parse_lpf(data) == {
            "status": 1,
            "cross": 180,
            "phase": 0,
            "level": 0,
            "main_filter": 0,
            "sub_filter": 1,
            "sub_delay": 0,
        }
