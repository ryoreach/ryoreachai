# Ryoreach AI API Reference

## Base URL

- Development: `http://127.0.0.1:8765`
- Production: Configured via environment

## Authentication

Most endpoints require JWT authentication via Bearer token.

```
Authorization: Bearer <access_token>
```

### POST /api/v1/auth/register
Register a new user account.

**Request Body:**
```json
{
  "username": "photographer",
  "email": "photo@example.com",
  "password": "SecurePass123!"
}
```

**Response (201):**
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

### POST /api/v1/auth/login
Authenticate and receive tokens.

**Request Body:**
```json
{
  "username": "photographer",
  "password": "SecurePass123!"
}
```

### POST /api/v1/auth/refresh
Refresh an expired access token.

**Request Body:**
```json
{
  "refresh_token": "eyJhbGciOi..."
}
```

## Photo Management

### GET /api/v1/photos
List photos with filtering and pagination.

**Query Parameters:**
- `page` (default: 1)
- `page_size` (default: 50, max: 200)
- `rating_min` (0-5)
- `is_flagged` (boolean)
- `is_rejected` (boolean)
- `format` (jpg, png, dng, etc.)
- `scene` (sunset, portrait, etc.)
- `search` (text search in filename/caption)

### POST /api/v1/photos
Create a new photo record.

### GET /api/v1/photos/{photo_id}
Get photo details.

### PATCH /api/v1/photos/{photo_id}
Update photo metadata.

### DELETE /api/v1/photos/{photo_id}
Delete a photo record.

## AI Auto Edit

### POST /api/v1/ai/auto/{photo_id}
Run AI auto edit analysis on a photo.

**Response:**
```json
{
  "photo_id": "abc-123",
  "suggestions": [
    {
      "edit_type": "scene_enhance",
      "edit_name": "Portrait Enhancement",
      "parameters": {
        "exposure": 0.3,
        "contrast": 5,
        "highlights": -15
      },
      "confidence": 0.85,
      "description": "Softens skin, enhances eyes, and balances skin tones"
    }
  ],
  "applied_parameters": {
    "exposure": 0.3,
    "contrast": 5
  },
  "scene_type": "portrait",
  "processing_time_ms": 145.23
}
```

### POST /api/v1/ai/auto/oneclick/{photo_id}
One-click enhancement using AI.

### POST /api/v1/ai/auto/specialized/{photo_id}
Apply specialized style enhancement.

**Query Parameters:**
- `style`: portrait, landscape, wildlife, wedding, product, night, street, travel, food, drone, architecture, sports, macro, real_estate

## AI Detection

### POST /api/v1/ai/detect/scene/{photo_id}
Detect scene type(s) in a photo.

### POST /api/v1/ai/detect/objects/{photo_id}
Detect objects in a photo.

### POST /api/v1/ai/detect/batch-detect
Batch scene detection for multiple photos.

## AI Masking

### POST /api/v1/ai/mask/generate/{photo_id}
Generate AI masks for a photo.

**Query Parameters:**
- `mask_types`: sky, people, face, hair, skin, eyes, teeth, clothes, road, grass, mountain, ocean, building, tree, vehicle, animal, background, foreground, shadow, highlight

### GET /api/v1/ai/mask/{photo_id}
Get all masks for a photo.

## Generative AI

### POST /api/v1/ai/generative/generate
Generate AI content for a photo.

**Request Body:**
```json
{
  "photo_id": "abc-123",
  "content_type": "caption",
  "style": "professional"
}
```

**Content Types:** caption, keywords, title, instagram_caption, seo_metadata, alt_text, hashtags, client_description

## Photo Culling

### POST /api/v1/ai/culling/analyze/{photo_id}
Analyze a photo for culling decisions.

### POST /api/v1/ai/culling/batch-analyze
Batch analyze photos for culling.

## Batch Processing

### POST /api/v1/batch/edit
Batch edit multiple photos.

### POST /api/v1/batch/export
Batch export photos.

### POST /api/v1/batch/caption
Batch generate captions.

### POST /api/v1/batch/keyword
Batch generate keywords.

### GET /api/v1/batch/jobs
List all batch jobs.

### GET /api/v1/batch/jobs/{job_id}
Get job status.

## Search

### POST /api/v1/search/photos
Natural language photo search.

**Request Body:**
```json
{
  "query": "Show me all sunset photos",
  "page": 1,
  "page_size": 50
}
```

### POST /api/v1/search/natural
Process natural language queries.

## License

### POST /api/v1/license/activate
Activate a license key.

### GET /api/v1/license/status
Get current license status.

### POST /api/v1/license/deactivate
Deactivate current license.

## Health

### GET /health
Basic health check.

### GET /api/v1/health/system
Detailed system information.
