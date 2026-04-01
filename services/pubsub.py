import json
from datetime import datetime, timezone
from typing import Any

from google.cloud import pubsub_v1


class PostEventsPublisher:
    def __init__(self, publisher: pubsub_v1.PublisherClient, topic_path_post: str, topic_path_comment: str):
        self.publisher = publisher
        self.topic_path_post = topic_path_post
        self.topic_path_comment = topic_path_comment

    def publish_post_created(self, post: dict[str, Any]) -> str:
        # Keep event payload JSON-friendly for external consumers.
        event_payload = {
            # "event_type": "post.created",
            # "occurred_at": datetime.now(timezone.utc).isoformat(),
            # "post": {
                "id": post["id"],
                "title": post["title"],
                "content": post["content"],
                "username": post["username"],
                "created_at": str(post["created_at"].isoformat()),
                "updated_at": str(post["updated_at"].isoformat()),
            # },
        }

        future = self.publisher.publish(
            self.topic_path_post,
            json.dumps(event_payload).encode("utf-8"),
            event_type="post.created",
        )
        return future.result(timeout=10)
    
    def publish_comment_added(self, post_id: int, comment: dict[str, Any]) -> str:
        event_payload = {
            "post_id": post_id,
                "username": comment["username"],
                "content": comment["content"],
                "created_at": str(comment["created_at"].isoformat()),
            
        }

        future = self.publisher.publish(
            self.topic_path_comment,
            json.dumps(event_payload).encode("utf-8"),
            event_type="comment.added",
        )
        return future.result(timeout=10)
    

    def publish_like_added(self, post_id: int, like: dict[str, Any]) -> str:
        event_payload = {
            "post_id": post_id,
                "username": like["username"],
                "created_at": str(like["created_at"].isoformat()),
                "created_at": str(comment["created_at"].isoformat()),
            
        }

        future = self.publisher.publish(
            self.topic_path_comment,
            json.dumps(event_payload).encode("utf-8"),
            event_type="like.added",
        )
        return future.result(timeout=10)
