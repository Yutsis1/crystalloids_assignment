import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    google_cloud_project: str | None
    google_oauth_client_id: str | None
    google_oauth_client_secret: str | None
    firestore_collection: str
    firestore_metadata_collection: str
    firestore_post_counter_document: str
    project_id: str | None
    database_url: str | None
    storage_bucket: str | None
    debug_mode: bool

@lru_cache
def get_settings() -> Settings:
    return Settings(
        google_cloud_project=os.getenv("GOOGLE_CLOUD_PROJECT", "crystalloids-candidates"),
        google_oauth_client_id=os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
        google_oauth_client_secret=os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
        firestore_collection=os.getenv("FIRESTORE_COLLECTION", "posts"),
        firestore_metadata_collection=os.getenv("FIRESTORE_METADATA_COLLECTION", "_metadata"),
        firestore_post_counter_document=os.getenv("FIRESTORE_POST_COUNTER_DOCUMENT", "post_counter"),
        project_id = os.getenv("FIREBASE_PROJECT_ID", "crystalloids-candidates"),
        database_url = os.getenv("FIREBASE_DATABASE", "roman-assignment-store"),
        storage_bucket = os.getenv("FIREBASE_STORAGE_BUCKET", "crystalloids-candidates.appspot.com"),
        debug_mode = os.getenv("DEBUG_MODE", "false").lower() == "true",
    )