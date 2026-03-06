def test_list_sources_empty(client):
    response = client.get("/api/sources")
    assert response.status_code == 200
    assert response.json() == []


def test_create_source(client):
    data = {
        "name": "Test RSS Feed",
        "source_type": "rss",
        "url": "https://example.com/feed.xml",
        "jurisdiction": "us_federal",
        "scraper_key": "rss",
    }
    response = client.post("/api/sources", json=data)
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Test RSS Feed"
    assert body["source_type"] == "rss"
    assert body["jurisdiction"] == "us_federal"
    assert body["id"] is not None
    assert body["enabled"] is True


def test_get_source(client):
    data = {
        "name": "Test Feed",
        "source_type": "rss",
        "url": "https://example.com/feed.xml",
        "jurisdiction": "eu",
        "scraper_key": "rss",
    }
    create_resp = client.post("/api/sources", json=data)
    source_id = create_resp.json()["id"]

    response = client.get(f"/api/sources/{source_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Test Feed"


def test_get_source_not_found(client):
    response = client.get("/api/sources/999")
    assert response.status_code == 404


def test_update_source(client):
    data = {
        "name": "Original Name",
        "source_type": "rss",
        "url": "https://example.com/feed.xml",
        "jurisdiction": "uk",
        "scraper_key": "rss",
    }
    create_resp = client.post("/api/sources", json=data)
    source_id = create_resp.json()["id"]

    update_resp = client.put(f"/api/sources/{source_id}", json={"name": "Updated Name"})
    assert update_resp.status_code == 200
    assert update_resp.json()["name"] == "Updated Name"


def test_delete_source(client):
    data = {
        "name": "To Delete",
        "source_type": "rss",
        "url": "https://example.com/feed.xml",
        "jurisdiction": "us_ca",
        "scraper_key": "rss",
    }
    create_resp = client.post("/api/sources", json=data)
    source_id = create_resp.json()["id"]

    delete_resp = client.delete(f"/api/sources/{source_id}")
    assert delete_resp.status_code == 204

    get_resp = client.get(f"/api/sources/{source_id}")
    assert get_resp.status_code == 404


def test_list_sources_filter_jurisdiction(client):
    for jurisdiction in ["us_federal", "eu", "us_federal"]:
        client.post("/api/sources", json={
            "name": f"Feed {jurisdiction}",
            "source_type": "rss",
            "url": "https://example.com/feed.xml",
            "jurisdiction": jurisdiction,
            "scraper_key": "rss",
        })

    response = client.get("/api/sources?jurisdiction=us_federal")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_create_source_invalid_url(client):
    data = {
        "name": "Bad URL",
        "source_type": "rss",
        "url": "not-a-url",
        "jurisdiction": "us_federal",
        "scraper_key": "rss",
    }
    response = client.post("/api/sources", json=data)
    assert response.status_code == 422
