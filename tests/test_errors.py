class TestErrorPages:
    def test_404_page(self, client):
        response = client.get("/nonexistent-route")
        assert response.status_code == 404
        assert "404" in response.text
        assert "Page Not Found" in response.text

    def test_401_page_requires_auth(self, client):
        response = client.get("/dashboard")
        assert response.status_code == 401
        assert "Unauthorized" in response.text or "401" in response.text

    def test_400_on_invalid_register(self, client):
        response = client.post("/register", data={
            "username": "ab",
            "email": "invalid",
            "password": "12",
            "confirm_password": "34",
        })
        assert response.status_code == 400
