from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.transport import requests
from google.oauth2 import id_token
from model.api.models import CommentCreate, PostCreate, PostResponse, PostUpdate
from config.config import get_settings
from services.firestore import PostRepository

app = FastAPI(title="Posts API")

# Simple Bearer auth for demo purposes.
# Send: Authorization: Bearer <google_id_token>
security = HTTPBearer()
optional_security = HTTPBearer(auto_error=False)

AuthCreds = Annotated[HTTPAuthorizationCredentials, Depends(security)]
OptionalAuthCreds = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(optional_security),
]


def get_current_username(credentials: AuthCreds) -> str:
    settings = get_settings()
    # temp solutions antill client auth is implemented
    if settings.debug_mode:
        return "debug_user"
        
    client_id = settings.google_oauth_client_id

    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server auth configuration missing",
        )

    raw_token = credentials.credentials.strip()
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    try:
        token_payload = id_token.verify_oauth2_token(
            raw_token,
            requests.Request(),
            client_id,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google token",
        )

    issuer = token_payload.get("iss")
    if issuer not in {"accounts.google.com", "https://accounts.google.com"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token issuer",
        )

    email = token_payload.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token does not include email",
        )

    return email


def get_optional_username(credentials: OptionalAuthCreds) -> str:
    if credentials is None:
        return "anon"

    settings = get_settings()
    client_id = settings.google_oauth_client_id
    if not client_id:
        return "anon"

    raw_token = credentials.credentials.strip()
    if not raw_token:
        return "anon"

    try:
        token_payload = id_token.verify_oauth2_token(
            raw_token,
            requests.Request(),
            client_id,
        )
    except ValueError:
        return "anon"

    issuer = token_payload.get("iss")
    if issuer not in {"accounts.google.com", "https://accounts.google.com"}:
        return "anon"

    email = token_payload.get("email")
    if not email:
        return "anon"

    return email


@app.post("/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def add_post(
    post: PostCreate,
    repository: PostRepository,
    username: str = Depends(get_current_username),
):
    return repository.create_post(post, username)


@app.get("/posts", response_model=list[PostResponse])
def get_all_posts(repository: PostRepository):
    return repository.list_posts()


@app.get("/posts/{post_id}", response_model=PostResponse)
def get_post_by_id(post_id: int, repository: PostRepository):
    post = repository.get_post(post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    return post


@app.get("/posts/user/{username}", response_model=list[PostResponse])
def get_posts_by_username(
    username: str,
    repository: PostRepository,
):
    return repository.list_posts_by_username(username)


@app.patch("/posts/{post_id}/comments", response_model=PostResponse)
def add_comment(
    post_id: int,
    comment: CommentCreate,
    repository: PostRepository,
    username: str = Depends(get_optional_username),
):
    updated_post = repository.add_comment(post_id, username, comment.content)
    if not updated_post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    return updated_post


@app.put("/posts/{post_id}", response_model=PostResponse)
def update_post(
    post_id: int,
    post_update: PostUpdate,
    repository: PostRepository,
    username: str = Depends(get_current_username),
):
    post = repository.get_post(post_id)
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

    updated_post = repository.update_post(post_id, update_data)
    if not updated_post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    return updated_post


@app.delete("/posts/{post_id}", status_code=status.HTTP_200_OK)
def delete_post(
    post_id: int,
    repository: PostRepository,
    username: str = Depends(get_current_username),
):
    post = repository.get_post(post_id)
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

    deleted_post = repository.delete_post(post_id)
    return {"message": "Post deleted successfully", "post": deleted_post}