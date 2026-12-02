# Routes Documentation

## Overview

The routes layer provides RESTful API endpoints for interacting with the Lighthouse RDM (Reference Data Management) system. All routes (except health checks) are protected by the [`AuthMiddleware`](../middleware/auth_middleware.py) and enforce role-based access control through permission checks.

The API implements a **versioned, temporal data model** where data changes are tracked through record versioning rather than destructive updates.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Client Request                         │
└──────────────────────────────────────────────────────────────┘
                             ↓
                    [AuthMiddleware]
                    (validates JWT, loads permissions)
                             ↓
┌──────────────────────────────────────────────────────────────┐
│                         Router                                │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  • Health Router     (/health)                         │  │
│  │  • User Router       (/user/info)                      │  │
│  │  • Tables Router     (/tables/...)                     │  │
│  │  • Create Router     (POST /tables/{table})            │  │
│  │  • Update Router     (PUT /tables/{table}/{id})        │  │
│  │  • Delete Router     (DELETE /tables/{table}/{id})     │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
                             ↓
                [Permission Check - require_permission_or_403]
                             ↓
                    [Database Operation]
                             ↓
                        [Response]
```

---

### Metadata Columns

Every table includes standard metadata columns:

| Column                | Type        | Description                                                     |
| --------------------- | ----------- | --------------------------------------------------------------- |
| `_id_`                | Primary Key | Auto-generated unique identifier for each record version        |
| `_current_`           | Boolean     | `true` for the current version, `false` for historical versions |
| `_status_`            | String      | Record status (e.g., `published`, `draft`)                      |
| `_action_`            | String      | Last action performed: `insert`, `update`, or `delete`          |
| `_record_start_date_` | Timestamp   | When this version became active                                 |
| `_record_end_date_`   | Timestamp   | When this version was superseded (9999-12-31 for current)       |
| `_last_modified_by_`  | String      | Username of the last person to modify this record               |
| `_last_modified_on_`  | Timestamp   | Timestamp of the last modification                              |

### Versioning Behavior

#### Insert (POST)

- Creates a new record with `_action_ = "insert"`
- Sets `_current_ = True`
- Initializes all metadata fields

#### Update (PUT)

- **Non-metadata column updates** (versioned):
  1. Closes the current version (`_current_ = False`, sets `_record_end_date_`)
  2. Creates a new version with updated values
  3. New version has `_action_ = "update"`, `_current_ = True`
  4. New primary key (`_id_`) is generated
- **Metadata-only updates** (in-place):
  1. Updates the existing record in place
  2. No new version created
  3. Only refreshes `_last_modified_by_` and `_last_modified_on_`

#### Delete (DELETE)

- **Soft delete** (versioned):
  1. Closes the current version (`_current_ = False`, sets `_record_end_date_`)
  2. Creates a new version with `_action_ = "delete"`
  3. New version has `_current_ = True`
  4. Data is preserved for audit trails

---

## API Endpoints

### Health Check

#### `GET /api/v1/health`

**Purpose:** Service health check endpoint.

**Authentication:** None (excluded from AuthMiddleware)

**Response:**

```json
{
  "status": "healthy"
}
```

**Use Case:** Load balancer health checks, monitoring, readiness probes.

**File:** [`health.py`](health.py:6)

---

### User Information

#### `GET /api/v1/user/info`

**Purpose:** Returns the authenticated user's identity and permissions.

**Authentication:** Required (JWT bearer token)

**Permissions:** None (all authenticated users can access their own info)

**Response:**

```json
{
  "id": "user-oid-from-azure-ad",
  "username": "user@example.com",
  "display_name": "John Doe",
  "email": "john.doe@example.com",
  "groups": ["rdm-dev-editor", "rdm-dev-reader"],
  "permissions": {
    "platform": [],
    "schema": {
      "reference": ["table:list", "table:read"]
    },
    "table": {
      "reference.states": ["table:insert", "table:update"]
    }
  },
  "loaded_at": "2026-06-29T10:30:00.000Z"
}
```

**Use Case:** Client-side permission checks, user profile displays, debugging authorization issues.

**File:** [`user.py`](user.py:7)

---

### Table Operations

#### `GET /api/v1/tables/list`

**Purpose:** Lists all tables in the configured schema.

**Authentication:** Required

**Permissions:** `schema:{SCHEMA}` → `table:list`

**Query Parameters:** None

**Response:**

```json
{
  "count": 5,
  "tables": ["states", "countries", "currencies", "timezones", "languages"]
}
```

**Caching:**

- In-memory cache with 1-hour TTL
- Thread-safe cache refresh with lock to prevent stampede
- Cache is shared across all requests

**Implementation Details:**

- Queries `pg_catalog.pg_tables` for table metadata
- Filters by configured schema name
- Returns simple list of table names

**File:** [`tables.py`](tables.py:28)

---

#### `GET /api/v1/tables/{table_name}`

**Purpose:** Retrieves paginated rows from a specific table.

**Authentication:** Required

**Permissions:** `table:{SCHEMA}.{table_name}` → `table:read`

**Path Parameters:**

- `table_name` (string): Name of the table

**Query Parameters:**

- `limit` (integer, default: 1000, range: 1-1000): Maximum rows to return
- `offset` (integer, default: 0, min: 0): Number of rows to skip

**Response:**

```json
{
  "limit": 100,
  "offset": 0,
  "row_count": 50,
  "data": [
    {
      "_id_": "123e4567-e89b-12d3-a456-426614174000",
      "_current_": true,
      "_status_": "published",
      "_action_": "insert",
      "_record_start_date_": "2026-01-15T10:00:00.000Z",
      "_record_end_date_": "9999-12-31T23:59:59.999Z",
      "_last_modified_by_": "john.doe",
      "_last_modified_on_": "2026-01-15T10:00:00.000Z",
      "state_code": "CA",
      "state_name": "California",
      "country_code": "US"
    },
    ...
  ]
}
```

**Use Cases:**

- Table data exploration
- Building paginated UIs
- Exporting table data in chunks

**Implementation Notes:**

- Returns all columns (including metadata)
- Maximum limit of 1000 rows per request (prevents memory issues)
- Uses parameterized queries to prevent SQL injection

**File:** [`tables.py`](tables.py:111)

---

#### `GET /api/v1/tables/{table_name}/info`

**Purpose:** Retrieves table metadata (schema, row count) without fetching actual data.

**Authentication:** Required

**Permissions:** `table:{SCHEMA}.{table_name}` → `table:read`

**Path Parameters:**

- `table_name` (string): Name of the table

**Response:**

```json
{
  "table": "reference.states",
  "total_rows": 1523,
  "column_count": 12,
  "columns": [
    {
      "name": "_id_",
      "data_type": "uuid"
    },
    {
      "name": "state_code",
      "data_type": "character varying"
    },
    {
      "name": "state_name",
      "data_type": "character varying"
    },
    {
      "name": "_current_",
      "data_type": "boolean"
    },
    ...
  ]
}
```

**Use Cases:**

- Building dynamic forms based on table schema
- Displaying table statistics
- Validating data types before inserts/updates
- API documentation generation

**Implementation Details:**

- Queries `information_schema.columns` for column metadata
- Uses `COUNT(*)` for total row count
- Returns 404 if table doesn't exist or user lacks visibility

**File:** [`tables.py`](tables.py:176)

---

### Create Operations

#### `POST /api/v1/tables/{table_name}`

**Purpose:** Inserts a new record into the specified table.

**Authentication:** Required

**Permissions:** `table:{SCHEMA}.{table_name}` → `table:insert`

**Path Parameters:**

- `table_name` (string): Target table name

**Request Body:**

```json
{
  "values": {
    "state_code": "TX",
    "state_name": "Texas",
    "country_code": "US"
  }
}
```

**Response:**

```json
{
  "status": "success",
  "message": "Record create successfully.",
  "data": {
    "_id_": "987fcdeb-51a2-43c1-b123-456789abcdef",
    "_current_": true,
    "_status_": "published",
    "_action_": "insert",
    "_record_start_date_": "2026-06-29T14:30:00.000Z",
    "_record_end_date_": "9999-12-31T23:59:59.999Z",
    "_last_modified_by_": "john.doe",
    "_last_modified_on_": "2026-06-29T14:30:00.000Z",
    "state_code": "TX",
    "state_name": "Texas",
    "country_code": "US"
  }
}
```

**Automatic Metadata:**
The following fields are automatically set (user should not provide them):

- `_current_`: `true`
- `_status_`: `"published"`
- `_action_`: `"insert"`
- `_record_start_date_`: Current UTC timestamp
- `_last_modified_by_`: Username from JWT
- `_last_modified_on_`: Current UTC timestamp

**Validation:**

- Request body must contain `values` field
- `values` must be a non-empty object
- Returns 400 for invalid body structure

**Error Responses:**

- `400` — Invalid request body
- `403` — User lacks `table:insert` permission
- `503` — Database connection unavailable
- `500` — Database query error

**File:** [`create.py`](create.py:20)

---

### Update Operations

#### `PUT /api/v1/tables/{table_name}/{row_key}`

**Purpose:** Updates an existing record, creating a new version or updating in-place depending on which columns are modified.

**Authentication:** Required

**Permissions:** `table:{SCHEMA}.{table_name}` → `table:update`

**Path Parameters:**

- `table_name` (string): Target table name
- `row_key` (string): Primary key value of the record to update

**Query Parameters:**

- `key_column` (string, default: `"_id_"`): Name of the primary key column

**Request Body:**

```json
{
  "values": {
    "state_name": "California (Updated)",
    "population": 39500000
  }
}
```

**Response:**

```json
{
  "status": "success",
  "message": "Record updated successfully.",
  "data": {
    "_id_": "new-uuid-generated",
    "_current_": true,
    "_status_": "published",
    "_action_": "update",
    "_record_start_date_": "2026-06-29T15:00:00.000Z",
    "_record_end_date_": "9999-12-31T23:59:59.999Z",
    "_last_modified_by_": "jane.smith",
    "_last_modified_on_": "2026-06-29T15:00:00.000Z",
    "state_code": "CA",
    "state_name": "California (Updated)",
    "population": 39500000
  }
}
```

**Behavior:**

1. **Non-Metadata Column Updates** (Versioned Update):
   - If any non-metadata column is updated (columns not wrapped in underscores)
   - Process:
     1. Fetch the current record
     2. Close the current version (`_current_ = False`, set `_record_end_date_`)
     3. Create a new version with updated values
     4. New version gets a new `_id_` (primary key)
     5. Set `_action_ = "update"`, `_current_ = True`
   - Creates audit trail of all changes

2. **Metadata-Only Updates** (In-Place Update):
   - If only metadata columns are updated (e.g., `_status_`)
   - Updates the existing record directly
   - No new version created
   - Only refreshes `_last_modified_by_` and `_last_modified_on_`
   - This ability may be removed in future versions

**Metadata Column Detection:**
Columns are considered metadata if they start AND end with underscores (e.g., `_status_`, `_current_`).

**Validation:**

- Request body must contain `values` field
- `values` must be a non-empty object
- Record must exist (404 if not found)

**Error Responses:**

- `400` — Invalid request body
- `403` — User lacks `table:update` permission
- `404` — No record found with specified key
- `503` — Database connection unavailable
- `500` — Database query error

**Use Cases:**

- Updating reference data values (versioned)
- Changing record status (in-place)
- Workflow state transitions (in-place)

**File:** [`update.py`](update.py:19)

---

### Delete Operations

#### `DELETE /api/v1/tables/{table_name}/{row_key}`

**Purpose:** Soft-deletes a record by creating a new version with `_action_ = "delete"`.

**Authentication:** Required

**Permissions:** `table:{SCHEMA}.{table_name}` → `table:delete`

**Path Parameters:**

- `table_name` (string): Target table name
- `row_key` (string): Primary key value of the record to delete

**Query Parameters:**

- `key_column` (string, default: `"_id_"`): Name of the primary key column

**Response:**

```json
{
  "status": "success",
  "message": "Record deleted successfully.",
  "data": {
    "_id_": "new-uuid-for-delete-version",
    "_current_": true,
    "_status_": "published",
    "_action_": "delete",
    "_record_start_date_": "2026-06-29T16:00:00.000Z",
    "_record_end_date_": "9999-12-31T23:59:59.999Z",
    "_last_modified_by_": "admin.user",
    "_last_modified_on_": "2026-06-29T16:00:00.000Z",
    "state_code": "CA",
    "state_name": "California",
    ...
  }
}
```

**Soft Delete Process:**

1. Fetch the current record
2. Close the current version (`_current_ = False`, set `_record_end_date_`)
3. Create a new version with:
   - `_action_ = "delete"`
   - `_current_ = True`
   - `_status_ = "published"`
   - All original data preserved
   - New `_id_` generated
   - Updated `_record_start_date_` and modification timestamps

**Why Soft Delete?**

- Maintains complete audit trail
- Allows recovery of deleted data
- Tracks who deleted what and when
- Supports compliance requirements

**Hard Delete:**
There is no hard delete endpoint. Physical deletion would require direct database access with appropriate permissions.

**Validation:**

- Record must exist (404 if not found)

**Error Responses:**

- `403` — User lacks `table:delete` permission
- `404` — No record found with specified key
- `503` — Database connection unavailable
- `500` — Database query error

**File:** [`delete.py`](delete.py:71)

---

## Router Configuration

### [`__init__.py`](api/v1/routes/__init__.py)

**Purpose:** Aggregates all individual routers into a single router instance.

**Router Registration Order:**

1. Create Router (`POST /tables/{table_name}`)
2. Update Router (`PUT /tables/{table_name}/{row_key}`)
3. Delete Router (`DELETE /tables/{table_name}/{row_key}`)
4. Tables Router (`GET /tables/...`)
5. User Router (`GET /user/info`)
6. Health Router (`GET /health`)

**Export:**

```python
router = APIRouter()
router.include_router(create_router)
router.include_router(update_router)
router.include_router(delete_router)
router.include_router(tables_router)
router.include_router(user_router)
router.include_router(health_router)
```

This combined router is then mounted in the main FastAPI app with the `/v1` prefix.

---

## Permission Requirements

All endpoints (except `/health`) require specific permissions:

| Endpoint                                | Resource Type | Scope                   | Action                    |
| --------------------------------------- | ------------- | ----------------------- | ------------------------- |
| `GET /user/info`                        | —             | —                       | None (authenticated only) |
| `GET /tables/list`                      | `schema`      | `{SCHEMA}`              | `table:list`              |
| `GET /tables/{table_name}`              | `table`       | `{SCHEMA}.{table_name}` | `table:read`              |
| `GET /tables/{table_name}/info`         | `table`       | `{SCHEMA}.{table_name}` | `table:read`              |
| `POST /tables/{table_name}`             | `table`       | `{SCHEMA}.{table_name}` | `table:insert`            |
| `PUT /tables/{table_name}/{row_key}`    | `table`       | `{SCHEMA}.{table_name}` | `table:update`            |
| `DELETE /tables/{table_name}/{row_key}` | `table`       | `{SCHEMA}.{table_name}` | `table:delete`            |

**Permission Check Pattern:**

```python
settings = get_settings()
scope = f"{settings.SCHEMA}.{table_name}"
user = request.state.user
permissions = user.get("permissions", {})

require_permission_or_403(
    permissions=permissions,
    resource_type="table",
    scope=scope,
    action="table:read"
)
```

See [Middleware Documentation](../middleware/documentation.md) for details on how permissions are loaded and evaluated.

---

## Error Handling

### Standard HTTP Status Codes

| Code  | Meaning               | When Used                            |
| ----- | --------------------- | ------------------------------------ |
| `200` | OK                    | Successful GET request               |
| `201` | Created               | Successful POST request              |
| `400` | Bad Request           | Invalid request body or parameters   |
| `401` | Unauthorized          | Missing or invalid JWT token         |
| `403` | Forbidden             | User lacks required permission       |
| `404` | Not Found             | Table or record doesn't exist        |
| `500` | Internal Server Error | Unexpected database or server error  |
| `503` | Service Unavailable   | Database connection pool unavailable |

### Error Response Format

```json
{
  "detail": "User lacks required permission"
}
```

For 403 errors with detailed permission info:

```json
{
  "detail": {
    "message": "Forbidden",
    "required": {
      "resource": "table",
      "scope": "reference.states",
      "action": "table:update"
    }
  }
}
```

### Common Errors

#### 400 Bad Request

```json
{
  "detail": "Request body must contain 'values' field."
}
```

#### 403 Forbidden

```json
{
  "detail": {
    "message": "Forbidden",
    "required": {
      "resource": "table",
      "scope": "reference.states",
      "action": "table:insert"
    }
  }
}
```

#### 404 Not Found

```json
{
  "detail": "No row found with _id_ = '123e4567-e89b-12d3-a456-426614174000'."
}
```

#### 503 Service Unavailable

```json
{
  "detail": "Database connection unavailable. Please try again later."
}
```

---

## Database Connection Management

All route handlers use a shared connection pool:

```python
try:
    pool = get_connection_pool()
except ConnectionError as e:
    logger.exception(f"Failed to get connection pool.")
    raise HTTPException(
        status_code=503,
        detail="Database connection unavailable. Please try again later.",
    )

with pool.connection() as conn:
    with conn.cursor() as cursor:
        # Execute query
        cursor.execute(query, params)
        conn.commit()
```

**Connection Pool Details:**

- OAuth-authenticated connections (see [middleware documentation](../middleware/documentation.md#database-connectivity))
- Automatic token refresh
- Min connections: 1, Max connections: 10
- Connection lifetime: 50 minutes (rotates before token expiry)

---

## SQL Injection Prevention

All queries use **parameterized queries** with `psycopg` to prevent SQL injection:

### Safe: Parameterized Query

```python
query = sql.SQL("""
    SELECT * FROM {}.{}
    WHERE {} = %s
""").format(
    sql.Identifier(schema_name),
    sql.Identifier(table_name),
    sql.Identifier(key_column),
)
cursor.execute(query, [row_key])
```

- `sql.Identifier()`: Safely escapes table/column names
- `%s` placeholders: Safely escapes values
- Parameters passed separately to `execute()`

### Unsafe (Never Do This)

```python
# ❌ String interpolation - vulnerable to SQL injection
query = f"SELECT * FROM {schema_name}.{table_name} WHERE _id_ = '{row_key}'"
cursor.execute(query)
```

---

## Logging

All route handlers use Python's `logging` module:

```python
import logging
logger = logging.getLogger(__name__)

# Log connection errors
logger.error(f"Failed to get connection pool: {e}")

# Log unexpected errors (automatically done via exception handlers)
```

**Log Levels:**

- `ERROR`: Database connection failures, unexpected errors
- `WARNING`: (not currently used in routes)
- `INFO`: (not currently used in routes)

---

## Testing Guide

### Testing with cURL

#### Health Check

```bash
curl -X GET http://localhost:8000/api/v1/health
```

#### Get User Info

```bash
curl -X GET http://localhost:8000/api/v1/user/info \
  -H "Authorization: Bearer <your-jwt-token>"
```

#### List Tables

```bash
curl -X GET http://localhost:8000/api/v1/tables/list \
  -H "Authorization: Bearer <your-jwt-token>"
```

#### Get Table Data

```bash
curl -X GET "http://localhost:8000/api/v1/tables/states?limit=10&offset=0" \
  -H "Authorization: Bearer <your-jwt-token>"
```

#### Get Table Metadata

```bash
curl -X GET http://localhost:8000/api/v1/tables/states/info \
  -H "Authorization: Bearer <your-jwt-token>"
```

#### Create Record

```bash
curl -X POST http://localhost:8000/api/v1/tables/states \
  -H "Authorization: Bearer <your-jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "state_code": "TX",
      "state_name": "Texas",
      "country_code": "US"
    }
  }'
```

#### Update Record

```bash
curl -X PUT "http://localhost:8000/api/v1/tables/states/123e4567-e89b-12d3-a456-426614174000?key_column=_id_" \
  -H "Authorization: Bearer <your-jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "state_name": "Texas (Updated)"
    }
  }'
```

#### Delete Record

```bash
curl -X DELETE "http://localhost:8000/api/v1/tables/states/123e4567-e89b-12d3-a456-426614174000?key_column=_id_" \
  -H "Authorization: Bearer <your-jwt-token>"
```

---

## Related Documentation

- [Middleware Documentation](../middleware/documentation.md) — Authentication, authorization, and database connectivity
- [FastAPI Documentation](https://fastapi.tiangolo.com/) — Framework reference
- [psycopg3 Documentation](https://www.psycopg.org/psycopg3/docs/) — PostgreSQL driver
- [Databricks SQL Documentation](https://docs.databricks.com/sql/index.html) — SQL warehouse details

---

## Appendix: Complete Endpoint Reference

| Method   | Path                                    | Auth | Permission           | Description                |
| -------- | --------------------------------------- | ---- | -------------------- | -------------------------- |
| `GET`    | `/api/v1/health`                        | No   | None                 | Health check               |
| `GET`    | `/api/v1/user/info`                     | Yes  | None                 | Get current user info      |
| `GET`    | `/api/v1/tables/list`                   | Yes  | `schema:table:list`  | List all tables            |
| `GET`    | `/api/v1/tables/{table_name}`           | Yes  | `table:table:read`   | Get table data (paginated) |
| `GET`    | `/api/v1/tables/{table_name}/info`      | Yes  | `table:table:read`   | Get table metadata         |
| `POST`   | `/api/v1/tables/{table_name}`           | Yes  | `table:table:insert` | Create new record          |
| `PUT`    | `/api/v1/tables/{table_name}/{row_key}` | Yes  | `table:table:update` | Update existing record     |
| `DELETE` | `/api/v1/tables/{table_name}/{row_key}` | Yes  | `table:table:delete` | Soft-delete record         |
