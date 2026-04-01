from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from model.api.models import PostCreate, PostResponse, PostUpdate

app = FastAPI(title="Posts API")

# Simple Bearer auth for demo purposes.
# Send: Authorization: Bearer <username>
security = HTTPBearer()

# In-memory storage (replace with a real database in production)
posts_db: dict[int, dict] = {}
next_post_id = 1


AuthCreds = Annotated[HTTPAuthorizationCredentials, Depends(security)]


def get_current_username(credentials: AuthCreds) -> str:
    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    # Demo-only: token value itself is the username
    return token


@app.post("/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def add_post(post: PostCreate, username: str = Depends(get_current_username)):
    global next_post_id

    now = datetime.now(timezone.utc)
    new_post = {
        "id": next_post_id,
        "title": post.title,
        "content": post.content,
        "username": username,
        "created_at": now,
        "updated_at": now,
    }

    posts_db[next_post_id] = new_post
    next_post_id += 1
    return new_post


@app.get("/posts", response_model=list[PostResponse])
def get_all_posts():
    return list(posts_db.values())


@app.get("/posts/{post_id}", response_model=PostResponse)
def get_post_by_id(post_id: int):
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    return post


@app.get("/posts/user/{username}", response_model=list[PostResponse])
def get_posts_by_username(username: str):
    user_posts = [post for post in posts_db.values() if post["username"] == username]
    return user_posts


@app.put("/posts/{post_id}", response_model=PostResponse)
def update_post(
    post_id: int,
    post_update: PostUpdate,
    username: str = Depends(get_current_username),
):
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    if post["username"] != username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can update only your own posts",
        )

    update_data = post_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update",
        )

    post.update(update_data)
    post["updated_at"] = datetime.now(timezone.utc)
    posts_db[post_id] = post
    return post


@app.delete("/posts/{post_id}", status_code=status.HTTP_200_OK)
def delete_post(post_id: int, username: str = Depends(get_current_username)):
    post = posts_db.get(post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    if post["username"] != username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can delete only your own posts",
        )

    deleted_post = posts_db.pop(post_id)
    return {"message": "Post deleted successfully", "post": deleted_post}