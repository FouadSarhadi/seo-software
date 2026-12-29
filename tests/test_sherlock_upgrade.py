"""Persisted identities must survive a product rename and a fresh launch."""
from hashlib import sha256
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from seo_analysis.connectors import google
from seo_analysis.storage.history import History
from seo_analysis.ui import studio


def test_open_existing_project_and_search_console_after_upgrade(tmp_path, monkeypatch):
    pytest.importorskip("google_auth_oauthlib")
    folder = tmp_path / "SEOStudio"
    project = "نمونه"
    site = "https://example.test/"
    existing = History(studio.studio_workspace(folder))
    existing.add_project(project, website=site, search_defaults=("IR", "fa"))
    existing.set_google_connection(project, "gsc", site, "Site")
    identity = json.dumps([str((folder / "data").resolve()), project, "gsc"])
    key = sha256(identity.encode()).hexdigest()

    def platform_dirs(name, appauthor):
        assert appauthor is False
        return SimpleNamespace(user_data_path=tmp_path / name)

    class ExistingVault:
        def get_password(self, service, account):
            # Frozen pre-upgrade identifiers, deliberately independent of app constants.
            assert service == "SEO Analysis Software Google OAuth" and account == key
            return json.dumps({"refresh_token": "test", "client_id": "test", "client_secret": "test"})

    monkeypatch.setattr(studio, "PlatformDirs", platform_dirs)
    monkeypatch.setattr(google, "native_keyring", ExistingVault)
    workspace = studio.studio_workspace()
    assert workspace.data_dir == folder / "data"
    with TestClient(studio.create_studio(port=8972), base_url="http://127.0.0.1:8972") as browser:
        page = browser.get("/")
        assert page.status_code == 200 and page.url.path == "/seo/dashboard"
        assert site in page.text and "Sherlock" in page.text and "Sync GSC" in page.text
    connection = google.GoogleConnection(workspace, project, "gsc")
    with connection.session() as (prop, session):
        assert prop == site and session.credentials.refresh_token == "test"
        assert session.credentials.scopes == ["https://www.googleapis.com/auth/webmasters.readonly"]
    assert History(workspace).targets(project)[0]["url"] == site
