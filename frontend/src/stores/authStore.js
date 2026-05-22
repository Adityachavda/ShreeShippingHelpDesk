import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export const useAuthStore = create(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      setSession: ({ access_token, refresh_token }, user = null) =>
        set({ accessToken: access_token, refreshToken: refresh_token, user }),
      setUser: (user) => set({ user }),
      logout: () => set({ accessToken: null, refreshToken: null, user: null })
    }),
    {
      name: 'enterprise-helpdesk-auth'
    }
  )
);
