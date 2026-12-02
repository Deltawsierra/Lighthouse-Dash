'use client';

import { createContext, useContext } from 'react';
import type { PermissionBlob } from '~/lib/api';

export interface AuthContextValue {
  displayName: string | null;
  username: string | null;
  roles: string[];
  rolesLoading: boolean;
  /** Raw blob from /api/v1/user/info, for hasPermission(). Null until loaded. */
  permissions: PermissionBlob | null;
}

export const AuthContext = createContext<AuthContextValue>({
  displayName: null,
  username: null,
  roles: [],
  rolesLoading: true,
  permissions: null,
});

export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}

export interface AuthConfigContextValue {
  // Whether Azure AD auth is configured at runtime (resolved by AuthProvider
  // via /api/config). When false, AuthGuard renders the dev bypass.
  authConfigured: boolean;
}

export const AuthConfigContext = createContext<AuthConfigContextValue>({
  authConfigured: false,
});

export function useAuthConfig(): AuthConfigContextValue {
  return useContext(AuthConfigContext);
}
