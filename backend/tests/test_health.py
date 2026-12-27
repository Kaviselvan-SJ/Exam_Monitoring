def test_health_check_endpoint(test_client):
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "timestamp" in data


def test_model_health_checks_live_pipeline(online_client, monkeypatch):
    from services.analysis_service import default_analysis_service

    response = online_client.get("/api/v1/health/ml")
    assert response.status_code == 200
    data = response.json()
    assert data["model_version"] == default_analysis_service.inference_engine.model_version
    assert data["classifier"] == "RandomForestClassifier"
    assert data["synthetic_prediction"] == "NORMAL"
    assert 0 <= data["synthetic_risk_score"] <= 1

    monkeypatch.setattr(default_analysis_service, "inference_engine", None)
    assert online_client.get("/api/v1/health/ml").status_code == 503
