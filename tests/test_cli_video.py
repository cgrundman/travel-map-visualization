import pytest

from main import parse_args


def test_video_options():
    args = parse_args(["-o", "mp4", "--fps", "15", "--quality", "20"])
    assert args.fps == 15
    assert args.quality == 20


@pytest.mark.parametrize("argv", [
    ["--fps", "15"],
    ["--quality", "20"],
    ["-o", "mp4", "--fps", "0"],
    ["-o", "mp4", "--fps", "121"],
    ["-o", "mp4", "--fps", "2"],
    ["-o", "mp4", "--quality", "52"],
    ["-o", "mp4", "--quality", "-1"],
])
def test_invalid_video_options(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)
