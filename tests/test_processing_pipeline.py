from unittest.mock import patch

from processing.pipeline import process_pending_records

@patch("processing.pipeline.save_processed_record")
@patch("processing.pipeline.get_pending_records")
def test_successful_processing(get_records, save):
    get_records.return_value = [
        {
            "id": "record-1",
            "provider": "github",
            "payload": {
                "name": "sample-project",
                "stargazers_count": 100
            }
        }
    ]

    result = process_pending_records()

    assert result == {
        "total": 1,
        "processed": 1,
        "failed": 0
    }

    save.assert_called_once()

    record_id, summary = save.call_args.args

    assert record_id == "record-1"
    assert summary["title"] == "sample-project"
    assert summary["metrics"]["stars"] == 100


@patch("processing.pipeline.save_processed_record")
@patch("processing.pipeline.mark_processing_failed")
@patch("processing.pipeline.get_pending_records")
def test_invalid_record(get_records, fail, save):
    get_records.return_value = [
        {
            "id": "record-1",
            "provider": "github",
            "payload": {}
        }
    ]

    result = process_pending_records()

    assert result["processed"] == 0
    assert result["failed"] == 1

    fail.assert_called_once_with("record-1")
    save.assert_not_called()


@patch("processing.pipeline.save_processed_record")
@patch("processing.pipeline.mark_processing_failed")
@patch("processing.pipeline.get_pending_records")
def test_failure_does_not_stop_processing(
    get_records, fail, save
):
    get_records.return_value = [
        {
            "id": "record-1",
            "provider": "github",
            "payload": {}
        },
        {
            "id": "record-2",
            "provider": "huggingface",
            "payload": {"id": "example/bert"}
        }
    ]

    result = process_pending_records()

    assert result["total"] == 2
    assert result["processed"] == 1
    assert result["failed"] == 1

    fail.assert_called_once_with("record-1")
    save.assert_called_once()


@patch("processing.pipeline.get_pending_records")
def test_no_pending_records(get_records):
    get_records.return_value = []

    result = process_pending_records()

    assert result == {
        "total": 0,
        "processed": 0,
        "failed": 0
    }