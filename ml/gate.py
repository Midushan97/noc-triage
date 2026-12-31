"""The release gate: one pure function, used by the cloud pipeline and by the local failure test."""


def apply_gate(metrics, thresholds):
    checks = {
        "macro_f1": metrics["macro_f1"] >= thresholds["min_macro_f1"],
        "min_class_recall": min(metrics["recall"].values()) >= thresholds["min_class_recall"],
        "security_recall": metrics["recall"].get("Security_GSOC", 0.0) >= thresholds["min_security_recall"],
        "p95_latency": metrics["p95_latency_ms"] <= thresholds["max_p95_latency_ms"],
        "model_size": metrics["model_size_mb"] <= thresholds["max_model_size_mb"],
        "test_rows": metrics["test_rows"] >= thresholds["min_test_rows"],
    }
    return {"passed": int(all(checks.values())), "failed_checks": [k for k, ok in checks.items() if not ok]}
