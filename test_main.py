import pytest
import json
from main import LogAnalyzer, ReportBuilder


def test_validate_report_type_ok_and_fail():
    assert LogAnalyzer.validate_report_type("average") == "average"
    with pytest.raises(ValueError):
        LogAnalyzer.validate_report_type("bad")


def test_validate_date_ok_and_fail():
    assert LogAnalyzer.validate_date("2025-01-01") == "2025-01-01"
    with pytest.raises(ValueError):
        LogAnalyzer.validate_date("2025-13-40")


def test_process_log_line_adds_data():
    analyzer = LogAnalyzer()
    line = json.dumps({
        "@timestamp": "2025-01-01T12:00:00Z",
        "url": "/api/test",
        "response_time": "0.5",
        "http_user_agent": "...",
        "status": 200,
    })
    analyzer.process_log_line(line, "2025-01-01")
    stats = analyzer.endpoints["/api/test"]
    assert stats["count"] == 1
    assert stats["response_times"] == [0.5]
    assert "..." in stats["user_agents"]
    assert "200" in stats["statuses"]


def test_process_log_line_invalid_json_ignored():
    analyzer = LogAnalyzer()
    analyzer.process_log_line("not-json", None)
    assert analyzer.endpoints == {}


def test_process_log_file(tmp_path):
    file = tmp_path / "log.json"
    logs = [
        json.dumps({"@timestamp": "2025-01-01T12:00:00Z", "url": "/api/test1", "response_time": 1, "status": 200}),
        json.dumps({"@timestamp": "2025-01-01T12:00:00Z", "url": "/api/test2", "response_time": 2, "status": 500}),
    ]
    file.write_text("\n".join(logs))

    analyzer = LogAnalyzer()
    analyzer.process_log_file(file, "2025-01-01")
    assert set(analyzer.endpoints.keys()) == {"/api/test1", "/api/test2"}


def test_report_builder_average():
    data = {"/a": {"count": 2, "response_times": [1, 2], "user_agents": set(), "statuses": {"200"}}}
    table = ReportBuilder.build(data, "average")
    assert "1.500s" in table.get_string()


def test_report_builder_user_agent_and_status():
    data = {
        "/a": {"count": 1, "response_times": [], "user_agents": {"..."}, "statuses": {"200", "500"}}
    }
    table1 = ReportBuilder.build(data, "user-agent")
    assert "..." in table1.get_string()
    table2 = ReportBuilder.build(data, "status")
    output = table2.get_string()
    assert "200" in output and "500" in output
