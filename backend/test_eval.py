import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from main import app
from db.database import SessionLocal
from db.models import User

client = TestClient(app)

# Override auth dependency to simulate admin
def override_get_current_user():
    db = SessionLocal()
    user = db.query(User).filter(User.username == "admin").first()
    db.close()
    return user

from api.auth import get_current_user
app.dependency_overrides[get_current_user] = override_get_current_user

try:
    response = client.post("/api/evaluate", json={
        "title": "The Daily News",
        "applicant_name": "Test User",
    })
    print("STATUS:", response.status_code)
    print("RESPONSE:", response.json())
except Exception as e:
    import traceback
    traceback.print_exc()
