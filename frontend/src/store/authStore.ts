import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { UserResponse, OrganizationResponse } from '../types'

interface AuthState {
  user: UserResponse | null
  token: string | null
  refreshToken: string | null
  currentOrg: OrganizationResponse | null
  isAuthenticated: boolean
  setAuth: (user: UserResponse, token: string, refreshToken: string, org?: OrganizationResponse) => void
  setOrg: (org: OrganizationResponse) => void
  updateUser: (user: Partial<UserResponse>) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      refreshToken: null,
      currentOrg: null,
      isAuthenticated: false,
      
      setAuth: (user, token, refreshToken, org) => set({
        user,
        token,
        refreshToken,
        currentOrg: org || null,
        isAuthenticated: true,
      }),
      
      setOrg: (org) => set({ currentOrg: org }),
      
      updateUser: (userData) => set((state) => ({
        user: state.user ? { ...state.user, ...userData } : null,
      })),
      
      logout: () => set({
        user: null,
        token: null,
        refreshToken: null,
        currentOrg: null,
        isAuthenticated: false,
      }),
    }),
    {
      name: 'agentflow-auth',
      partialize: (state) => ({
        token: state.token,
        refreshToken: state.refreshToken,
        user: state.user,
        currentOrg: state.currentOrg,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)