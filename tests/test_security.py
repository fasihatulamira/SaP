from unittest.mock import MagicMock, patch

from config import Config


def _restore_auth_defaults():
    Config.APP_ENV = "development"
    Config.AUTH_ENABLED = True
    Config.AUTH_ADMIN_USERNAME = "testadmin"
    Config.AUTH_ADMIN_PASSWORD = "testpass"
    Config.AUTH_USER_USERNAME = "testuser"
    Config.AUTH_USER_PASSWORD = "userpass"


class TestHealthEndpoint:
    @patch("app.database.get_db_cursor")
    def test_health_ok_hides_connection_details(self, mock_cursor, client):
        cursor = MagicMock()
        mock_cursor.return_value.__enter__.return_value = cursor

        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data == {"status": "ok", "db": "ok"}
        for leaked in ("host", "port", "database", "db_error", "user_set", "password_set"):
            assert leaked not in data

    @patch("app.database.get_db_cursor")
    def test_health_error_hides_exception_text(self, mock_cursor, client):
        mock_cursor.side_effect = Exception(
            'connection to server at "db.example.supabase.co", port 5432 failed'
        )

        response = client.get("/api/health")
        assert response.status_code == 503
        data = response.get_json()
        assert data == {"status": "error", "db": "error"}
        body = response.get_data(as_text=True)
        assert "db.example.supabase.co" not in body
        assert "5432" not in body
        assert "db_error" not in data


class TestRecordErrorLeak:
    @patch("app.database.get_topography_data")
    def test_records_503_hides_exception_detail(self, mock_get, auth_client):
        mock_get.side_effect = Exception(
            'connection to server at "db.example.supabase.co" failed'
        )

        response = auth_client.get("/api/records/topography")
        assert response.status_code == 503
        data = response.get_json()
        assert "detail" not in data
        assert "db.example.supabase.co" not in response.get_data(as_text=True)
        assert data["error"] == "Database unavailable. Please try again later."


class TestAuditLimitValidation:
    def test_non_integer_limit_returns_400(self, auth_client):
        response = auth_client.get("/api/audit?limit=abc")
        assert response.status_code == 400
        assert response.get_json()["error"] == "limit must be an integer."

    def test_non_positive_limit_returns_400(self, auth_client):
        response = auth_client.get("/api/audit?limit=0")
        assert response.status_code == 400
        assert response.get_json()["error"] == "limit must be a positive integer."

    @patch("app.database.get_audit_logs")
    def test_integer_limit_is_accepted(self, mock_logs, auth_client):
        mock_logs.return_value = []
        response = auth_client.get("/api/audit?limit=10")
        assert response.status_code == 200
        mock_logs.assert_called_once_with(limit=10)


class TestProductionAuthGuard:
    def test_production_requires_auth_when_passwords_missing(self, client):
        try:
            Config.APP_ENV = "production"
            Config.AUTH_ENABLED = True
            Config.AUTH_ADMIN_PASSWORD = ""
            Config.AUTH_USER_PASSWORD = ""

            assert Config.is_auth_required() is True

            api_response = client.get("/api/records/topography")
            assert api_response.status_code == 401

            me_response = client.get("/api/me")
            assert me_response.status_code == 401

            index_response = client.get("/")
            assert index_response.status_code == 302
            assert "/login" in index_response.location
        finally:
            _restore_auth_defaults()

    def test_development_can_skip_auth_when_passwords_missing(self, client):
        try:
            Config.APP_ENV = "development"
            Config.AUTH_ENABLED = True
            Config.AUTH_ADMIN_PASSWORD = ""
            Config.AUTH_USER_PASSWORD = ""

            assert Config.is_auth_required() is False
            response = client.get("/api/me")
            assert response.status_code == 200
            assert response.get_json()["role"] == "admin"
        finally:
            _restore_auth_defaults()

    def test_validate_production_auth_raises_without_passwords(self):
        try:
            Config.APP_ENV = "production"
            Config.AUTH_ENABLED = True
            Config.AUTH_ADMIN_PASSWORD = ""
            Config.AUTH_USER_PASSWORD = ""
            try:
                Config.validate_production_auth()
                raised = False
            except RuntimeError:
                raised = True
            assert raised is True
        finally:
            _restore_auth_defaults()


class TestSessionCookieDefaults:
    def test_login_sets_httponly_and_samesite_cookies(self, client):
        response = client.post(
            "/login",
            data={"username": "testadmin", "password": "testpass"},
            follow_redirects=False,
        )
        assert response.status_code == 302
        cookie = response.headers.get("Set-Cookie", "")
        assert "HttpOnly" in cookie
        assert "SameSite=Lax" in cookie
        assert "Secure" not in cookie
