import logging

from logger import setup_logging


def test_logs_are_written_to_rotating_file(tmp_path):
    setup_logging("INFO", log_dir=str(tmp_path))
    logging.getLogger("air_mouse.test").info("action=click")
    for handler in logging.getLogger().handlers:
        handler.flush()
    log_file = tmp_path / "air_mouse.log"
    assert log_file.exists()
    assert "action=click" in log_file.read_text(encoding="utf-8")


def test_unknown_level_falls_back_to_info(tmp_path):
    root = setup_logging("NOT_A_LEVEL", log_dir=str(tmp_path))
    assert root.level == logging.INFO
