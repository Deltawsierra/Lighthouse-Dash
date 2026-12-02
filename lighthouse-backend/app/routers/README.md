# Routers

## Return Structure Guidelines

Route return structures depend on the kind of information they return.

1. Routes which fetch a collection: wrap the list in a metadata envelope, e.g. {"data": [...], "count": n}.
2. Routes which fetch a single resource: return the object directly.
3. Routes which create or update a resource: return the affected resource directly.
4. Envelopes only go at the top level of a response. Lists nested inside an object return a plain array.
5. Entities have the same shape everywhere, regardless of whether they're the primary object or sub-object.
