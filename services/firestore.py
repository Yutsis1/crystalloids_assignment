from datetime import datetime, timezone
from functools import lru_cache
from typing import Annotated, Any

from fastapi import Depends, HTTPException, status
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import firestore
from google.cloud import pubsub_v1
from google.cloud.firestore_v1.base_query import FieldFilter
from model.api.models import PostCreate

from config.config import get_settings
from services.pubsub import PostEventsPublisher


class FirestorePostRepository:
    def __init__(self, client: firestore.Client, events_publisher: PostEventsPublisher):
        settings = get_settings()
        self.client = client
        self.events_publisher = events_publisher
        self.posts = client.collection(settings.firestore_collection)
        self.counter = client.collection(settings.firestore_metadata_collection).document(
            settings.firestore_post_counter_document
        )

    def _deserialize_post(self, document: firestore.DocumentSnapshot) -> dict[str, Any]:
        data = document.to_dict() or {}
        data["id"] = int(data["id"])
        return data

    def _next_post_id(self) -> int:
        transaction = self.client.transaction()

        @firestore.transactional
        def increment_counter(current_transaction: firestore.Transaction) -> int:
            snapshot = self.counter.get(transaction=current_transaction)
            next_post_id = 1
            if snapshot.exists:
                data = snapshot.to_dict() or {}
                next_post_id = int(data.get("next_post_id", 1))

            current_transaction.set(
                self.counter,
                {"next_post_id": next_post_id + 1},
                merge=True,
            )
            return next_post_id

        return increment_counter(transaction)

    def create_post(self, post: PostCreate, username: str) -> dict[str, Any]:
        post_id = self._next_post_id()
        now = datetime.now(timezone.utc)
        payload = {
            "id": int(post_id),
            "title": post.title,
            "content": post.content,
            "username": username,
            "created_at": now,
            "updated_at": now,
        }
        self.posts.document(str(post_id)).set(payload)
        self.events_publisher.publish_post_created(payload)
        return payload

    def list_posts(self) -> list[dict[str, Any]]:
        documents = self.posts.order_by("id").stream()
        return [self._deserialize_post(document) for document in documents]

    def get_post(self, post_id: int) -> dict[str, Any] | None:
        document = self.posts.document(str(post_id)).get()
        if not document.exists:
            return None
        return self._deserialize_post(document)

    def list_posts_by_username(self, username: str) -> list[dict[str, Any]]:
        documents = self.posts.where(filter=FieldFilter("username", "==", username)).stream()
        posts = [self._deserialize_post(document) for document in documents]
        return sorted(posts, key=lambda post: post["id"])

    def update_post(self, post_id: int, update_data: dict[str, Any]) -> dict[str, Any] | None:
        document = self.posts.document(str(post_id))
        snapshot = document.get()
        if not snapshot.exists:
            return None

        update_payload = {
            **update_data,
            "updated_at": datetime.now(timezone.utc),
        }
        document.set(update_payload, merge=True)
        refreshed = document.get()
        return self._deserialize_post(refreshed)

    def add_comment(self, post_id: int, username: str, content: str) -> dict[str, Any] | None:
        document = self.posts.document(str(post_id))
        snapshot = document.get()
        if not snapshot.exists:
            return None

        current_post = snapshot.to_dict() or {}
        current_comments = current_post.get("comments", [])
        if not isinstance(current_comments, list):
            current_comments = []

        now = datetime.now(timezone.utc)
        comment_payload = {
            "username": username,
            "content": content,
            "created_at": now,
        }

        document.set(
            {
                "comments": [*current_comments, comment_payload],
                "updated_at": now,
            },
            merge=True,
        )

        refreshed = document.get()
        self.events_publisher.publish_comment_added(post_id, comment_payload)
        return self._deserialize_post(refreshed)

    def delete_post(self, post_id: int) -> dict[str, Any] | None:
        document = self.posts.document(str(post_id))
        snapshot = document.get()
        if not snapshot.exists:
            return None

        post = self._deserialize_post(snapshot)
        document.delete()
        return post
    
    def like_post(
            self,
            post_id: int,
            username: str,
    ): 
        document = self.posts.document(str(post_id))
        snapshot = document.get()
        if not snapshot.exists:
            return None

        current_post = snapshot.to_dict() or {}
        current_likes = current_post.get("likes", [])
        if not isinstance(current_likes, list):
            current_likes = []

        now = datetime.now(timezone.utc)
        like_payload = {
            "username": username,
            "created_at": now,
        }

        document.set(
            {
                "likes": [*current_likes, like_payload],
                "updated_at": now,
            },
            merge=True,
        )

        refreshed = document.get()
        # self.events_publisher.publish_like_added(post_id, like_payload)
        return self._deserialize_post(refreshed)

        


@lru_cache
def _get_post_repository() -> FirestorePostRepository:
    settings = get_settings()
    try:
        client = firestore.Client(project=settings.google_cloud_project,
                                  database=settings.database_url,
                                  )
        publisher_client = pubsub_v1.PublisherClient()
        topic_path_post = publisher_client.topic_path(
            settings.google_cloud_project,
            settings.pubsub_post_created_topic,
        )
    except DefaultCredentialsError as exc:
        raise RuntimeError(
            "Google Cloud credentials are not configured. Set GOOGLE_APPLICATION_CREDENTIALS locally or run on Cloud Run with a service account that can access Firestore and Pub/Sub."
        ) from exc

    topic_path_comment = publisher_client.topic_path(
        settings.google_cloud_project,
        settings.pubsub_comment_added_topic,
    )
    events_publisher = PostEventsPublisher(publisher_client, topic_path_post, topic_path_comment)
    return FirestorePostRepository(client, events_publisher)


def get_post_repository() -> FirestorePostRepository:
    try:
        return _get_post_repository()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


PostRepository = Annotated[FirestorePostRepository, Depends(get_post_repository)]