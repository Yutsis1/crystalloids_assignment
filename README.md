# Posts API

This service stores posts in Google Firestore and is ready to run locally or on Cloud Run.

## Firestore setup

1. Create or reuse a Google Cloud project.
2. Enable the Firestore API and create a Firestore database in Native mode.
3. For Cloud Run, use a service account with at least the `Cloud Datastore User` role.
4. To publish post-created events, grant the same service account the `Pub/Sub Publisher` role.
5. For local development, authenticate with one of these options:

	- `gcloud auth application-default login`
	- Set `GOOGLE_APPLICATION_CREDENTIALS` to a service-account JSON file path

6. Optionally set these environment variables:

	- `GOOGLE_CLOUD_PROJECT` if the project cannot be inferred automatically
	- `GOOGLE_OAUTH_CLIENT_ID` to enable Google OAuth token verification
	- `FIRESTORE_COLLECTION` to override the default `posts` collection
	- `FIRESTORE_METADATA_COLLECTION` to override the default `_metadata` collection used for the post ID counter
	- `PUBSUB_POST_CREATED_TOPIC` to override the default post-created Pub/Sub topic (`post-created`)

## Pub/Sub post-created event

When a post is created through `POST /posts`, the API publishes a Pub/Sub event with:

- `event_type`: `post.created`
- `occurred_at`: event timestamp
- `post`: created post payload (`id`, `title`, `content`, `username`, `created_at`, `updated_at`)

## Google OAuth authentication

Protected endpoints require a Google ID token in the Authorization header.

1. Create an OAuth 2.0 Client ID in Google Cloud Console (Web application).
2. Set `GOOGLE_OAUTH_CLIENT_ID` to that client ID in your environment.
3. From your frontend, sign in with Google and obtain the ID token.
4. Send requests with:

```bash
Authorization: Bearer <google_id_token>
```

The API validates token signature, audience, issuer, and extracts `email` as the authenticated username.

## Local run

Install dependencies and start the API:

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## Cloud Run notes

Cloud Run uses Application Default Credentials automatically. The main requirement is that the deployed service account can access Firestore.

The container now respects the `PORT` environment variable injected by Cloud Run.
