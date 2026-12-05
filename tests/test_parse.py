"""Tests for the pure LinkPlay response-parsing logic.

The device identifiers are synthetic. Response shapes mirror what WiiM
firmware (Linkplay.5.2.x) returns, parsed defensively: ``getStatusEx`` is
standard LinkPlay JSON, ``getSubLPF`` carries the DSP fields that
``setSubLPF`` writes, and pair ownership is found by scanning
``subwooferGetPairInfo`` for the subwoofer's UUID rather than binding to one
response shape, because that endpoint's schema is undocumented.
"""

import parse

SUB_UUID = "FEDCBA9876543210FEDCBA98"
MAIN_UUID = "0123456789ABCDEF01234567"


class TestParseStatusEx:
    def test_reads_uuid_and_name(self):
        text = (
            '{"uuid":"0123456789ABCDEF01234567","DeviceName":"Living Room",'
            '"firmware":"Linkplay.5.2.804553"}'
        )
        assert parse.parse_status_ex(text) == {
            "uuid": MAIN_UUID,
            "name": "Living Room",
        }

    def test_missing_fields_are_none(self):
        assert parse.parse_status_ex("{}") == {"uuid": None, "name": None}

    def test_malformed_json_returns_empty_fields(self):
        assert parse.parse_status_ex("not json") == {"uuid": None, "name": None}


class TestParsePairOwner:
    def test_owner_when_sub_uuid_present(self):
        text = '{"subwoofer":[{"uuid":"FEDCBA9876543210FEDCBA98","state":"paired"}]}'
        assert parse.is_paired_to(text, SUB_UUID) is True

    def test_case_insensitive_match(self):
        text = '{"uuid":"fedcba9876543210fedcba98"}'
        assert parse.is_paired_to(text, SUB_UUID) is True

    def test_not_owner_when_absent(self):
        text = '{"subwoofer":[]}'
        assert parse.is_paired_to(text, SUB_UUID) is False

    def test_empty_response_is_not_owner(self):
        assert parse.is_paired_to("", SUB_UUID) is False

    def test_blank_uuid_never_matches(self):
        text = '{"uuid":"FEDCBA9876543210FEDCBA98"}'
        assert parse.is_paired_to(text, "") is False

    def test_full_entry_shape_from_firmware(self):
        # The owning main lists the sub with name/uuid/key/type/online/disable
        # and pads the JSON with spaces; the substring scan still matches.
        text = (
            '{ "subwoofer": [ { "name": "Test Sub", '
            '"uuid": "FEDCBA9876543210FEDCBA98", "key": "aKZrJGkd", '
            '"type": "wireless", "online": 1, "disable": 0 } ] }'
        )
        assert parse.is_paired_to(text, SUB_UUID) is True

    def test_empty_list_with_spaces_is_not_owner(self):
        assert parse.is_paired_to('{ "subwoofer": [ ] }', SUB_UUID) is False


class TestParseLpf:
    def test_reads_dsp_fields_as_ints(self):
        text = (
            '{"status":"1","cross":"80","phase":"0","level":"-3",'
            '"main_filter":"0","sub_filter":"0","sub_delay":"5"}'
        )
        assert parse.parse_lpf(text) == {
            "status": 1,
            "cross": 80,
            "phase": 0,
            "level": -3,
            "main_filter": 0,
            "sub_filter": 0,
            "sub_delay": 5,
        }

    def test_partial_response_keeps_present_fields(self):
        assert parse.parse_lpf('{"cross":"90"}') == {"cross": 90}

    def test_non_numeric_value_is_dropped(self):
        assert parse.parse_lpf('{"cross":"on","level":"-2"}') == {"level": -2}

    def test_malformed_json_returns_empty(self):
        assert parse.parse_lpf("garbage") == {}

    def test_firmware_shape_floats_and_extra_fields(self):
        # The firmware returns the DSP values as floats and mixes in fields
        # the entities don't use. The parser coerces the known fields to int
        # and drops the rest.
        text = (
            '{"status":1,"delay_main_sub":"1.0","plugged":1,"output_mode":1,'
            '"cross":180.000000,"phase":0.000000,"level":0.000000,"mix_sub":1,'
            '"main_filter":0,"sub_filter":1,"sub_delay":0.000000,"linein_delay":30.00}'
        )
        assert parse.parse_lpf(text) == {
            "status": 1,
            "cross": 180,
            "phase": 0,
            "level": 0,
            "main_filter": 0,
            "sub_filter": 1,
            "sub_delay": 0,
        }


class TestCommandSucceeded:
    def test_ok_variants_are_success(self):
        assert parse.command_succeeded("OK") is True
        assert parse.command_succeeded('{"status":"OK"}') is True

    def test_failed_is_not_success(self):
        assert parse.command_succeeded('{"status":"Failed"}') is False

    def test_empty_is_not_success(self):
        assert parse.command_succeeded("") is False
