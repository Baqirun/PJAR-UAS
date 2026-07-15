import io
import os

import pytest

from app.config import settings
from app.models import File as FileModel


class TestFileUpload:
    def test_upload_requires_auth(self, client):
        response = client.post("/upload", files={
            "file": ("test.txt", b"hello world", "text/plain")
        }, follow_redirects=False)
        assert response.status_code == 401

    def test_upload_success(self, auth_client, db_session, verified_user):
        content = b"Hello, this is a test file!"
        response = auth_client.post("/upload", files={
            "file": ("hello.txt", content, "text/plain")
        }, follow_redirects=False)
        assert response.status_code == 303
        assert "/dashboard" in response.headers.get("location", "")

        file_record = db_session.query(FileModel).filter(
            FileModel.original_filename == "hello.txt"
        ).first()
        assert file_record is not None
        assert file_record.file_size == len(content)
        assert file_record.user_id == verified_user.id

        stored_path = os.path.join(
            settings.UPLOAD_DIR, str(verified_user.id), file_record.stored_filename
        )
        assert os.path.exists(stored_path)
        with open(stored_path, "rb") as f:
            assert f.read() == content

        os.remove(stored_path)

    def test_upload_no_file(self, auth_client):
        response = auth_client.post("/upload", follow_redirects=False)
        assert response.status_code == 422

    @pytest.fixture(autouse=True)
    def cleanup(self):
        yield
        import shutil
        if os.path.exists(settings.UPLOAD_DIR):
            shutil.rmtree(settings.UPLOAD_DIR)


class TestFileDownload:
    def test_download_success(self, auth_client, db_session, verified_user):
        file_record = FileModel(
            stored_filename="stored_test.txt",
            original_filename="original_test.txt",
            file_size=4,
            content_type="text/plain",
            user_id=verified_user.id,
        )
        db_session.add(file_record)
        db_session.commit()
        db_session.refresh(file_record)

        user_dir = os.path.join(settings.UPLOAD_DIR, str(verified_user.id))
        os.makedirs(user_dir, exist_ok=True)
        file_path = os.path.join(user_dir, "stored_test.txt")
        with open(file_path, "w") as f:
            f.write("data")

        response = auth_client.get(f"/download/{file_record.id}")
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/octet-stream"

        os.remove(file_path)

    def test_download_requires_auth(self, client):
        response = client.get("/download/1")
        assert response.status_code == 401

    def test_download_not_found(self, auth_client):
        response = auth_client.get("/download/9999")
        assert response.status_code == 404

    def test_download_other_users_file(self, client, db_session, test_user, auth_client, verified_user):
        file_record = FileModel(
            stored_filename="other_stored.txt",
            original_filename="other.txt",
            file_size=3,
            content_type="text/plain",
            user_id=test_user.id,
        )
        db_session.add(file_record)
        db_session.commit()
        db_session.refresh(file_record)

        response = auth_client.get(f"/download/{file_record.id}")
        assert response.status_code in (401, 403)


class TestFileDelete:
    def test_delete_success(self, auth_client, db_session, verified_user):
        file_record = FileModel(
            stored_filename="delete_me.txt",
            original_filename="delete_me.txt",
            file_size=0,
            content_type="text/plain",
            user_id=verified_user.id,
        )
        db_session.add(file_record)
        db_session.commit()
        db_session.refresh(file_record)

        user_dir = os.path.join(settings.UPLOAD_DIR, str(verified_user.id))
        os.makedirs(user_dir, exist_ok=True)
        file_path = os.path.join(user_dir, "delete_me.txt")
        with open(file_path, "w") as f:
            f.write("x")

        response = auth_client.post(f"/delete/{file_record.id}", follow_redirects=False)
        assert response.status_code == 303

        deleted = db_session.query(FileModel).filter(FileModel.id == file_record.id).first()
        assert deleted is None
        assert not os.path.exists(file_path)

    def test_delete_requires_auth(self, client):
        response = client.post("/delete/1", follow_redirects=False)
        assert response.status_code == 401

    def test_delete_not_found(self, auth_client):
        response = auth_client.post("/delete/9999", follow_redirects=False)
        assert response.status_code == 404

    def test_delete_other_users_file(self, db_session, test_user, auth_client, verified_user):
        file_record = FileModel(
            stored_filename="other_del.txt",
            original_filename="other_del.txt",
            file_size=0,
            content_type="text/plain",
            user_id=test_user.id,
        )
        db_session.add(file_record)
        db_session.commit()
        db_session.refresh(file_record)

        response = auth_client.post(f"/delete/{file_record.id}", follow_redirects=False)
        assert response.status_code in (401, 403)
