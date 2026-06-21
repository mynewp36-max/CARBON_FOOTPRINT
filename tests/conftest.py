import os
import pytest
from web import app
from app import repository

@pytest.fixture(autouse=True)
def setup_test_db():
    """Isolate database history by redirecting calls to a temporary test file."""
    old_path = repository._storage_path
    test_path = "data/test_history.json"
    
    # Apply test storage path
    repository._storage_path = test_path
    repository._records_by_user = {}
    repository._summary_by_user = {}
    
    # Write empty storage log
    os.makedirs(os.path.dirname(test_path), exist_ok=True)
    with open(test_path, "w") as f:
        f.write("[]")
        
    repository._load_from_storage()
    
    yield
    
    # Tear down test storage
    if os.path.exists(test_path):
        try:
            os.remove(test_path)
        except OSError:
            pass
            
    # Restore production configurations
    repository._storage_path = old_path
    repository._records_by_user = {}
    repository._summary_by_user = {}
    repository._load_from_storage()

@pytest.fixture
def client():
    """Fixture to build a Flask test client instance."""
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as client:
        with app.app_context():
            yield client
