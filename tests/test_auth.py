from app.models import User


class TestRegister:
    def test_register_success(self, client, db_session):
        response = client.post("/register", data={
            "username": "newuser",
            "email": "new@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        assert response.status_code == 200
        assert "Verification Email Sent" in response.text

        user = db_session.query(User).filter(User.username == "newuser").first()
        assert user is not None
        assert user.is_verified is False
        assert user.verification_token is not None

    def test_register_password_mismatch(self, client):
        response = client.post("/register", data={
            "username": "newuser",
            "email": "new@example.com",
            "password": "password123",
            "confirm_password": "different",
        })
        assert response.status_code == 400
        assert "do not match" in response.text.lower()

    def test_register_short_password(self, client):
        response = client.post("/register", data={
            "username": "newuser",
            "email": "new@example.com",
            "password": "12345",
            "confirm_password": "12345",
        })
        assert response.status_code == 400
        assert "6 characters" in response.text.lower()

    def test_register_duplicate(self, client, test_user):
        response = client.post("/register", data={
            "username": "testuser",
            "email": "another@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        assert response.status_code == 400
        assert "already exists" in response.text.lower()


class TestVerify:
    def test_verify_success(self, client, db_session, test_user):
        token = test_user.verification_token
        response = client.get(f"/verify/{token}")
        assert response.status_code == 200
        assert "Email Verified" in response.text

        db_session.refresh(test_user)
        assert test_user.is_verified is True
        assert test_user.verification_token is None

    def test_verify_invalid_token(self, client):
        response = client.get("/verify/invalidtoken123")
        assert response.status_code == 400
        assert "Invalid" in response.text or "Verification Failed" in response.text


class TestLogin:
    def test_login_unverified(self, client, test_user):
        response = client.post("/login", data={
            "username": "testuser",
            "password": "password123",
        })
        assert response.status_code == 401
        assert "verify your email" in response.text.lower()

    def test_login_success(self, client, db_session, test_user):
        test_user.is_verified = True
        test_user.verification_token = None
        db_session.commit()

        response = client.post("/login", data={
            "username": "testuser",
            "password": "password123",
        }, follow_redirects=False)
        assert response.status_code == 303
        assert "/dashboard" in response.headers.get("location", "")

    def test_login_invalid_password(self, client, test_user):
        test_user.is_verified = True
        response = client.post("/login", data={
            "username": "testuser",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    def test_login_nonexistent(self, client):
        response = client.post("/login", data={
            "username": "nobody",
            "password": "password123",
        })
        assert response.status_code == 401


class TestLogout:
    def test_logout(self, auth_client):
        response = auth_client.get("/logout", follow_redirects=False)
        assert response.status_code == 303


class TestPageAccess:
    def test_index_accessible(self, client):
        response = client.get("/")
        assert response.status_code == 200

    def test_dashboard_requires_auth(self, client):
        response = client.get("/dashboard", follow_redirects=False)
        assert response.status_code == 401

    def test_register_redirect_when_logged_in(self, auth_client):
        response = auth_client.get("/register", follow_redirects=False)
        assert response.status_code == 303
        assert "/dashboard" in response.headers.get("location", "")

    def test_login_redirect_when_logged_in(self, auth_client):
        response = auth_client.get("/login", follow_redirects=False)
        assert response.status_code == 303
        assert "/dashboard" in response.headers.get("location", "")
