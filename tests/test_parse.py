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


class TestCommandSucceeded:
    def test_ok_variants_are_success(self):
        assert parse.command_succeeded("OK") is True
        assert parse.command_succeeded('{"status":"OK"}') is True

    def test_failed_is_not_success(self):
        assert parse.command_succeeded('{"status":"Failed"}') is False

    def test_empty_is_not_success(self):
        assert parse.command_succeeded("") is False
