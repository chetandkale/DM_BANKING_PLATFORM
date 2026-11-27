from types import SimpleNamespace

from banking_platform.alerting import pagerduty, slack_notifier


def _ctx():
    ti = SimpleNamespace(dag_id="d", task_id="t", try_number=4, log_url="http://af/log")
    return {
        "task_instance": ti,
        "exception": "x" * 5000,
        "run_id": "r1",
        "logical_date": "2026-11-27",
    }


def test_slack_payload_truncates_error_and_links_logs():
    p = slack_notifier.build_slack_payload(_ctx())
    att = p["attachments"][0]
    assert len(att["text"]) < 1700
    assert any("http://af/log" in f["value"] for f in att["fields"])


def test_slack_skips_without_webhook(monkeypatch):
    monkeypatch.delenv("SLACK_WEBHOOK_URL", raising=False)
    slack_notifier.slack_alert_on_failure(_ctx())  # must not raise


def test_slack_never_raises_on_http_error(monkeypatch):
    monkeypatch.setenv("SLACK_WEBHOOK_URL", "http://x")

    def boom(*a, **k):
        raise ConnectionError("down")

    monkeypatch.setattr(slack_notifier.requests, "post", boom)
    slack_notifier.slack_alert_on_failure(_ctx())


def test_pagerduty_dedup_key_is_stable_per_run():
    e = pagerduty.build_pagerduty_event(_ctx(), "key")
    assert e["dedup_key"] == "d.t.r1"
    assert e["payload"]["severity"] == "critical"


def test_pagerduty_skips_without_routing_key(monkeypatch):
    monkeypatch.delenv("PAGERDUTY_ROUTING_KEY", raising=False)
    pagerduty.pagerduty_alert_on_failure(_ctx())
