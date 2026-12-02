# Middleware Documentation

## Overview

The middleware layer provides authentication, authorization, database connectivity, and configuration management for the Lighthouse RDM API. It implements a secure, role-based access control (RBAC) system using Azure Entra ID for identity verification and custom permission logic for fine-grained resource access.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Incoming Request                        │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                     AuthMiddleware                           │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 1. Extract JWT from Authorization header              │ │
│  │ 2. Validate JWT against Azure Entra ID                │ │
│  │ 3. Extract user identity (oid, groups, email, etc.)   │ │
│  │ 4. Fetch permissions based on group → role mapping    │ │
│  │ 5. Hydrate request.state.user with context            │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                   Route Handler                              │
│  - Access request.state.user for identity                   │
│  - Use require_permission_or_403() for authorization checks │
└─────────────────────────────────────────────────────────────┘
```

---

## File Descriptions

### Core Middleware

#### [`auth_middleware.py`](app/middleware/auth_middleware.py)

**Purpose:** Central authentication middleware that intercepts all incoming requests (except excluded paths) and establishes user identity and permissions.

**Responsibilities:**

- Extracts JWT bearer tokens from the `Authorization` header
- Validates tokens against Azure Entra ID public keys
- Fetches user permissions based on Azure AD group membership
- Hydrates `request.state.user` with identity and permission context
- Handles authentication/authorization errors gracefully (401/403/503)
- Fails closed when authorization service is unavailable (503)

**Excluded Paths:** `/api/v1/health`, `/docs`, `/openapi.json`

**User Context Structure:**

```python
request.state.user = {
    "id": str,              # Azure Entra oid (object ID)
    "username": str,        # unique_name claim
    "display_name": str,    # name claim
    "email": str,           # upn (User Principal Name)
    "groups": list[str],    # Azure AD group IDs
    "permissions": dict,    # Computed permissions blob
    "loaded_at": datetime,  # Cache timestamp
}
```

---

### Authentication

#### [`entra.py`](app/controllers/auth/entra.py)

**Purpose:** JWT validation against Azure Entra ID (Microsoft identity platform).

**Key Functions:**

- `_get_jwks()`: Fetches and caches Azure Entra public signing keys (JWKS) from the OpenID Connect discovery endpoint
- `validate_and_decode_jwt(token)`: Validates JWT signature, audience, issuer, and expiration

**Validation Checks:**

- **Signature:** RS256 algorithm using Azure's public keys
- **Audience:** Must match `api://{AZURE_CLIENT_ID}`
- **Issuer:** Must be `https://sts.windows.net/{AZURE_TENANT_ID}/`
- **Expiration:** Token must not be expired

**Error Handling:** Raises `JwtValidationError` on validation failure.

#### [`get_token.py`](app/controllers/auth/get_token.py)

**Purpose:** Extract bearer tokens from HTTP Authorization headers.

**Key Functions:**

- `_get_jwt_token(request)`: Parses `Authorization: Bearer <token>` and returns the JWT string
- Handles malformed headers gracefully (returns `None`)

---

### Authorization

#### [`authorization.py`](app/controllers/auth/authorization.py)

**Purpose:** Core authorization logic for permission evaluation.

**Permission Model:**
Permissions are structured as a three-level hierarchy:

```python
{
    "platform": ["*"],              # Platform-wide permissions
    "schema": {
        "schema_name": ["action1", "action2"],
        "*": ["action"]             # Wildcard scopes
    },
    "table": {
        "schema.table": ["action1"],
        "*": ["*"]                  # Wildcard actions
    }
}
```

**Key Functions:**

- `has_permission(permissions, resource_type, scope, action)`: Core authorization check
  - Checks platform-level overrides first
  - Matches direct resource permissions
  - Supports schema → table inheritance (schema permissions cascade to tables)
  - Supports wildcard matching for scopes and actions
- `require_permission_or_403(permissions, resource_type, scope, action)`: Enforces permissions in route handlers, raises `HTTPException(403)` if denied

**Resource Types:**

- `platform`: System-wide operations
- `schema`: Schema-level operations (list tables, read metadata)
- `table`: Table-level operations (insert, update, delete, read)

**Matching Rules:**

- Action wildcard `*` grants all actions
- Scope wildcard `*` grants all scopes
- Hierarchical scope matching: `reference` grants access to `reference.states`, `reference.countries`, etc.
- Schema permissions inherit to tables: schema `read` permission grants table `read`

---

### Permissions

#### [`permissions.py`](app/controllers/auth/permissions.py)

**Purpose:** Transforms Azure AD group memberships into actionable permissions.

**Flow:**

```
Azure AD Groups → Roles → Actions → Permission Blob
```

**Key Functions:**

- `fetch_permissions(request, user_id, user_groups)`: Main entry point
  1. Checks TTL cache (5-minute TTL, 10k user capacity)
  2. In LOCAL mode, returns sample permissions
  3. Loads group → role mapping from kubeconfig
  4. Maps user's groups to roles
  5. Builds merged permission blob from all roles
  6. Caches and returns permissions

**Caching Strategy:**

- TTL cache with 5-minute expiration
- Cache key: user_id (Azure Entra oid)
- Max 10,000 cached users

**Dev Mode:** When `VERSION=LOCAL`, returns hardcoded sample permissions (read/write on `reference` schema).

#### [`roles_actions.py`](app/controllers/auth/roles_actions.py)

**Purpose:** Defines the role → permission mapping.

**Defined Roles:**

| Role     | Platform  | Schema Permissions | Table Permissions    |
| -------- | --------- | ------------------ | -------------------- |
| `reader` | None      | `*` → list, read   | None                 |
| `editor` | None      | `*` → list, read   | `*` → insert, update |
| `admin`  | `*` (all) | `*` → `*` (all)    | `*` → `*` (all)      |

**Design:** Roles are additive—users can have multiple roles, and permissions are merged.

### Database Connectivity

#### [`get_connection.py`](app/database/lakebase/get_connection.py)

**Purpose:** Manages OAuth-authenticated database connections to Databricks SQL warehouses.

**Key Components:**

1. **Workspace Client (`_get_workspace_client`)**
   - Initializes Databricks SDK client
   - **Service Principal Mode (Production):** Uses Azure client credentials
   - **PAT Mode (Local Dev):** Uses personal access token

2. **OAuth Connection Class (`OAuthConnection`)**
   - Custom `psycopg.Connection` subclass
   - Generates fresh OAuth credentials per connection
   - **Production:** Calls `client.postgres.generate_database_credential()` to mint short-lived tokens
   - **Local Dev:** Uses `DATABRICKS_TOKEN` from environment

3. **Connection Pool (`get_connection_pool`)**
   - Psycopg3 connection pooling
   - Min size: 1, Max size: 10
   - Max lifetime: 50 minutes (rotates before token expiry)
   - Max idle: 5 minutes
   - SSL required (`sslmode=require`)

**Authentication Modes:**
| Mode | Trigger | DB User | Credential Source |
|------|---------|---------|-------------------|
| Service Principal | `DATABRICKS_CLIENT_ID` is set | `DATABRICKS_CLIENT_ID` | Databricks SDK OAuth |
| PAT (Local Dev) | No `DATABRICKS_CLIENT_ID` | `PGUSER` | `DATABRICKS_TOKEN` |

---

### Configuration

#### [`settings.py`](api/v1/middleware/settings.py)

**Purpose:** Centralized configuration management using Pydantic settings.

**Settings Class:**

```python
class Settings(BaseSettings):
    # Azure Entra ID
    AZURE_TENANT_ID: str
    AZURE_CLIENT_ID: str

    # Databricks
    DATABRICKS_HOST: str
    HTTP_PATH: str
    DATABASE: str
    SCHEMA: str
    LAKEBASE_ENDPOINT_NAME: str
    PGPORT: str = "5432"
    PGHOST: str


    # Optional (deployment-specific)
    DATABRICKS_CLIENT_ID: Optional[str]      # Service principal
    DATABRICKS_CLIENT_SECRET: Optional[str]  # Service principal
    DATABRICKS_TOKEN: Optional[str]          # Local dev PAT
    PGUSER: Optional[str]
    VERSION: str = "DEV"

```

**Configuration Sources:**

1. Environment variables
2. `.env` file at `api/.env`
3. Case-insensitive matching

**Singleton Pattern:** `get_settings()` is cached with `@lru_cache` to ensure a single Settings instance per process.

#### [`get_schema_path.py`](api/v1/middleware/get_schema_path.py)

**Purpose:** Utility functions for retrieving catalog/schema paths.

**Functions:**

- `get_schema()`: Returns schema name
- `get_catalog()`: Returns catalog (database) name
- `get_schema_path()`: Returns fully-qualified path (`{catalog}.{schema}`)

---

## Authentication Flow

```mermaid
sequenceDiagram
    participant Client
    participant AuthMiddleware
    participant Entra as Azure Entra ID
    participant Permissions
    participant Handler as Route Handler

    Client->>AuthMiddleware: Request with JWT
    AuthMiddleware->>AuthMiddleware: Extract token (get_token.py)
    AuthMiddleware->>Entra: Validate JWT (entra.py)
    Entra-->>AuthMiddleware: Claims (oid, groups, email, etc.)
    AuthMiddleware->>Permissions: Fetch permissions (user_id, groups)
    Permissions->>Permissions: Map groups → roles → actions
    Permissions-->>AuthMiddleware: Permission blob
    AuthMiddleware->>AuthMiddleware: Hydrate request.state.user
    AuthMiddleware->>Handler: Forward request
    Handler->>Handler: Check permissions (authorization.py)
    Handler-->>Client: Response
```

### Step-by-Step

1. **Token Extraction**
   - Client sends `Authorization: Bearer <JWT>` header
   - [`get_token._get_jwt_token()`](api/v1/middleware/get_token.py:12) extracts the token

2. **JWT Validation**
   - [`entra.validate_and_decode_jwt()`](api/v1/middleware/entra.py:38) validates:
     - Token signature (RS256 with Azure public keys)
     - Audience matches API client ID
     - Issuer matches Azure tenant
     - Token has not expired
   - Returns decoded claims on success

3. **Identity Extraction**
   - Extract `oid` (user object ID) as primary identifier
   - Extract `groups` (list of Azure AD group IDs)
   - Extract `unique_name`, `name`, `upn` for display

4. **Permission Resolution**
   - [`permissions.fetch_permissions()`](api/v1/middleware/permissions.py:103) orchestrates:
     - Check cache for existing permissions (5-min TTL)
     - Load group mapping from env to map groups → roles
     - Load `roles_actions.py` to map roles → actions
     - Merge permissions from all roles (additive)
     - Cache result

5. **Request Context Hydration**
   - [`AuthMiddleware`](app/middleware/auth_middleware.py:64) sets `request.state.user` with complete context
   - Request proceeds to route handler

---

## Authorization Flow

```mermaid
sequenceDiagram
    participant Handler as Route Handler
    participant Authorization
    participant PermBlob as request.state.user.permissions

    Handler->>Handler: Extract request.state.user.permissions
    Handler->>Authorization: require_permission_or_403(perms, type, scope, action)
    Authorization->>Authorization: Check platform-level override
    alt Platform wildcard (*)
        Authorization-->>Handler: ✅ Allowed
    else Check direct resource match
        Authorization->>PermBlob: Check resource_type[scope]
        alt Scope + action match
            Authorization-->>Handler: ✅ Allowed
        else Check schema → table inheritance
            alt Schema permission covers table
                Authorization-->>Handler: ✅ Allowed
            else No match
                Authorization-->>Handler: ❌ 403 Forbidden
            end
        end
    end
```

### Step-by-Step

1. **Permission Check Invocation**
   - Route handler calls [`require_permission_or_403()`](app/controllers/auth/authorization.py:81)
   - Passes: `permissions` (from `request.state.user`), `resource_type`, `scope`, `action`

2. **Platform-Level Override**
   - Check if `permissions["platform"]` contains `*` (wildcard)
   - If yes, grant access immediately

3. **Direct Resource Match**
   - Check `permissions[resource_type][scope]` for the required action
   - Support wildcard scopes (`*`) and wildcard actions (`*`)
   - Support hierarchical scope matching (e.g., `reference` matches `reference.states`)

4. **Schema → Table Inheritance**
   - If resource type is `table` and no direct match:
     - Check if schema-level permissions grant the action
     - Example: `schema["reference"]["table:read"]` grants `table["reference.states"]["table:read"]`

5. **Deny by Default**
   - If no match found, raise `HTTPException(403)` with detailed error message

---

## Example Usage in Routes

### Checking Permissions

```python
from fastapi import Request, Depends
from app.core.auth import require_permission_or_403

@app.get("/tables/{schema}/{table}")
def read_table(schema: str, table: str, request: Request):
    # Extract permissions from request context
    permissions = request.state.user["permissions"]

    # Enforce permission check
    require_permission_or_403(
        permissions=permissions,
        resource_type="table",
        scope=f"{schema}.{table}",
        action="table:read"
    )

    # If we reach here, user is authorized
    return {"data": "..."}
```

### Accessing User Context

```python
@app.post("/tables/{schema}/{table}")
def update_table(schema: str, table: str, request: Request):
    # Access user identity
    user = request.state.user
    user_id = user["id"]
    email = user["email"]

    # Check permissions
    require_permission_or_403(
        permissions=user["permissions"],
        resource_type="table",
        scope=f"{schema}.{table}",
        action="table:update"
    )

    # Perform operation with audit trail
    log_action(user_id, email, "update", f"{schema}.{table}")
    return {"status": "updated"}
```

---

---

## Security Considerations

### Token Validation

- JWTs are validated against Azure Entra ID public keys
- Tokens are checked for expiration, audience, and issuer
- Invalid tokens result in 401 Unauthorized

### Fail-Closed Design

- If permission service is unavailable, requests fail with 503
- No default "allow" fallback in production
- Dev mode sample permissions only active when `VERSION=DEV`

### Cache Security

- Permissions cached for 5 minutes maximum
- Cache keyed by user ID (not group membership)
- Stale permissions could persist for up to 5 minutes after group changes

### Database Security

- OAuth tokens rotated automatically (50-minute connection lifetime)
- SSL/TLS required for all database connections
- Service principals follow principle of least privilege

### Token Handling

- Tokens never logged in production
- Debug token inspection only in development
- Tokens transmitted only via Authorization header (not query params or cookies)

---

## Troubleshooting

### Common Issues

#### 401 Unauthorized

- **Cause:** Missing or invalid JWT
- **Check:** Ensure `Authorization: Bearer <token>` header is present and token is valid
- **Debug:** Review token claims with [`_debug_token()`](get_connection.py) (dev only)

#### 403 Forbidden

- **Cause:** User lacks required permission
- **Check:** Review user's Azure AD group memberships
- **Verify:** Check group role mapping for group → role mapping
- **Debug:** Inspect `request.state.user["permissions"]` structure

#### 503 Service Unavailable

- **Cause:** Failed to fetch permissions from Databricks
- **Check:** Verify Databricks workspace client credentials
- **Check:** Ensure `LAKEBASE_ENDPOINT_NAME` is correct
- **Check:** Service principal has `postgres.generate_database_credential` permission

#### Database Connection Errors

- **Cause:** OAuth credential generation failure
- **Check:** Service principal credentials (`DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET`)
- **Check:** Endpoint name format: `projects/<id>/branches/<id>/endpoints/<id>`
- **Check:** Network connectivity to Databricks workspace

---

## Dependencies

- **FastAPI:** Web framework, middleware base
- **Starlette:** ASGI middleware components
- **python-jose:** JWT validation (RS256)t
- **Databricks SDK:** Workspace client, OAuth token generation
- **psycopg3:** PostgreSQL driver with connection pooling
- **pydantic-settings:** Configuration management
- **cachetools:** TTL-based permission caching
- **PyYAML:** Group mapping configuration

---

## Related Documentation

- [Databricks M2M OAuth Documentation](https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m)
- [Connecting external apps to LakeBase](https://learn.microsoft.com/en-us/azure/databricks/oltp/projects/external-apps-connect)
- [Azure Entra ID JWT Validation](https://learn.microsoft.com/en-us/azure/active-directory/develop/access-tokens)
- [FastAPI Middleware Guide](https://fastapi.tiangolo.com/advanced/middleware/)
- [psycopg3 Connection Pooling](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)
