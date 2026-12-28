import logging
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from lucid_api.inputs import clean_location, level_from_title, location_kind
from lucid_api.main import create_app

CITIES = {"austin", "chicago"}


class FakeModel:
    features = SimpleNamespace(places=SimpleNamespace(
        get_feature_names_out=lambda: np.array(["place=austin tx", "state=TX"])))

    def predict(self, df):
        self.seen = df.iloc[0].to_dict()
        return np.array([[50_049.0, 70_051.0, 90_000.0]])


@pytest.fixture
def model():
    return FakeModel()


@pytest.fixture
def client(model):
    with TestClient(create_app(model)) as c:
        yield c


def test_estimate(client, model):
    r = client.post("/estimate", json={"title": "Senior Director 2", "location": "Austin, TX",
                                       "description": "Pay is $90,000. " + "Lead teams. " * 40})
    body = r.json()
    assert r.status_code == 200 and (body["low"], body["middle"], body["high"]) == (50_000, 70_100, 90_000)
    assert body["status"] == "ok" and body["location_used"] and not body["limited_text"] and "2024" in body["basis"]
    assert "90" not in model.seen["description"] and model.seen["level"] == "Director"


def test_missing_location_and_short_text_are_reported(client):
    body = client.post("/estimate", json={"title": "Cook"}).json()
    assert body["status"] == "ok" and not body["location_used"] and body["limited_text"]


def test_outside_us_gets_no_number(client):
    body = client.post("/estimate", json={"title": "Cook", "location": "London, UK"}).json()
    assert body["status"] == "outside_us" and body["middle"] is None


@pytest.mark.parametrize("bad", [{}, {"title": " "}, {"title": "x", "description": "SECRET" * 4000}, {"title": "x", "z": 1}])
def test_invalid_input_is_rejected_without_echo(client, bad):
    r = client.post("/estimate", json=bad)
    assert r.status_code == 422 and "SECRET" not in r.text


def test_missing_model_file(monkeypatch, tmp_path):
    monkeypatch.setattr("lucid_api.main.MODEL_PATH", tmp_path / "none")
    with TestClient(create_app()) as c:
        assert c.get("/health").status_code == 503
        assert c.post("/estimate", json={"title": "Cook"}).status_code == 503


def test_posts_are_not_logged(client, caplog):
    with caplog.at_level(logging.DEBUG):
        client.post("/estimate", json={"title": "Cook SECRETWORD", "description": "SECRETWORD"})
    assert "SECRETWORD" not in caplog.text


@pytest.mark.parametrize("text,kind", [
    ("Austin, TX", "us"), ("Austin", "us"), ("Greater Chicago Area", "us"), ("Remote in Ohio", "us"), ("Fishers, IN", "us"), ("Remote (US)", "unknown"),
    ("Remote", "unknown"), ("Remote, United States", "unknown"), (None, "unknown"), ("Hybrid", "unknown"),
    ("London, UK", "outside"), ("Paris, France", "outside"), ("Remote, Germany", "outside")])
def test_location_kind(text, kind):
    assert location_kind(clean_location(text), CITIES) == kind


def test_level():
    assert level_from_title("Marketing Intern") == "Internship" and level_from_title("Internal Auditor") is None
