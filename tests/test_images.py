from fastapi.testclient import TestClient
from src.main import app
from src.routes.images import current_user

class FakeImages:
    def __init__(self, row):
        self.row = row
    def find_one(self, query):
        return self.row if self.row and all(self.row.get(k) == v for k, v in query.items()) else None

QUERY = {'user_id': 'alice', 'system_name': 'checks', 'prop_type': 'sun', 'position': 1}
PRIVATE = {'owner': 'alice', 'system_name': 'checks', 'prop_type': 'sun', 'position': 1,
           'visibility': 'private', 'content_type': 'image/png', 'data': b'image'}

def get_as(user, row=PRIVATE):
    app.state.images = FakeImages(row)
    app.dependency_overrides[current_user] = lambda: user
    try:
        return TestClient(app).get('/image', params=QUERY)
    finally:
        app.dependency_overrides.clear()

def test_private_image_requires_owner():
    assert get_as(None).status_code == 404
    assert get_as('bob').status_code == 404
    assert get_as('alice').content == b'image'

def test_public_image_is_available_and_never_cached():
    response = get_as(None, {**PRIVATE, 'visibility': 'public'})
    assert response.status_code == 200
    assert response.headers['cache-control'] == 'private, no-store'

def test_missing_visibility_is_private():
    row = {k: v for k, v in PRIVATE.items() if k != 'visibility'}
    assert get_as(None, row).status_code == 404
    assert get_as('bob', row).status_code == 404
    assert get_as('alice', row).status_code == 200

def test_anonymous_upload_is_denied():
    app.dependency_overrides[current_user] = lambda: None
    try:
        response = TestClient(app).post('/image', data={'system_name': 's', 'prop_type': 'sun', 'position': 1}, files={'image': ('a.png', b'bad', 'image/png')})
        assert response.status_code == 401
    finally:
        app.dependency_overrides.clear()
