"""Parsers: good, bad, partial and missing lines (test03 format from the sketch's Serial.printf)."""
from gp36station.core.parsers import parse_cam_stat, parse_test03

GOOD = ("[66012 ms] US L 199.2 R 203.0 cm | ENC L 23 (0) R 6 (1) | 0x68 who 0x68 a 0.78 0.02 0.69 g, "
        "w 0.1 -0.3 0.0 deg/s | 0x69 who 0x68 a -0.35 0.24 0.87 g, w 1.2 0.0 -0.4 deg/s")


def test_good_line():
    d = parse_test03(GOOD)
    assert d["t_ms"] == 66012 and d["us_l"] == 199.2 and d["us_r"] == 203.0
    assert d["enc_l"] == 23 and d["lvl_l"] == 0 and d["enc_r"] == 6 and d["lvl_r"] == 1
    assert d["imu"]["68"]["az"] == 0.69 and d["imu"]["69"]["gx"] == 1.2 and d["imu"]["69"]["who"] == "68"


def test_missing_imu_is_none_not_zero():
    d = parse_test03("[1000 ms] US L 20.5 R 21.0 cm | ENC L 0 (1) R 0 (1) | 0x68 --  | 0x69 --".replace("  |", " |"))
    assert d["imu"]["68"] is None and d["imu"]["69"] is None
    d = parse_test03("[1000 ms] US L 20.5 R 21.0 cm | ENC L 0 (1) R 0 (1) | 0x68 -- | 0x69 who 0x68 a 0.00 0.52 0.00 g, w 0.0 0.0 0.0 deg/s")
    assert d["imu"]["68"] is None and d["imu"]["69"]["ay"] == 0.52


def test_no_echo_is_missing():
    d = parse_test03("[5 ms] US L -1.0 R 21.0 cm | ENC L 1 (0) R 2 (0) | 0x68 -- | 0x69 --")
    assert d["us_l"] is None and d["us_r"] == 21.0


def test_dashes_in_base_fields():
    d = parse_test03("[5 ms] US L -- R -- cm | ENC L -- (-) R 7 (1) | 0x68 -- | 0x69 --")
    assert d["us_l"] is None and d["us_r"] is None and d["enc_l"] is None and d["lvl_l"] is None and d["enc_r"] == 7


def test_partial_and_bad_lines():
    for bad in ["", "   ", "[66012 ms] US L 12", "Guru Meditation Error: Core 1 panic'ed", "GP36 test03: ultrasonic",
                "[abc ms] US L 1 R 2 cm | ENC L 1 (0) R 1 (0)", None, 42]:
        assert parse_test03(bad) is None


def test_cut_imu_segment_is_missing_only_that_imu():
    d = parse_test03(GOOD[:GOOD.index("| 0x69") + 20])
    assert d is not None and d["imu"]["68"]["ax"] == 0.78 and d["imu"]["69"] is None


def test_garbled_imu_number():
    d = parse_test03("[5 ms] US L 1.0 R 2.0 cm | ENC L 1 (0) R 1 (0) | 0x68 who 0x68 a 0.1 x.y 0.9 g, w 0 0 0 deg/s | 0x69 --")
    assert d["imu"]["68"] is None


def test_cam_stat():
    s = parse_cam_stat("14.8 fps | 190 kB/s | 12.8 kB per frame | vga q12 | -40 dBm")
    assert s == {"fps": 14.8, "kbs": 190.0, "kb_frame": 12.8, "size": "vga", "q": 12, "rssi": -40}
    assert parse_cam_stat("garbage") is None and parse_cam_stat("") is None and parse_cam_stat(None) is None
