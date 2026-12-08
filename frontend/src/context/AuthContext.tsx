import { createContext, useContext, useEffect, useState } from 'react'
import { api } from '../services/api'
import type { User } from '../types'

type AuthValue = { user:User|null; loading:boolean; login:(email:string,password:string)=>Promise<void>; logout:()=>void }
const AuthContext = createContext<AuthValue | null>(null)
export function AuthProvider({children}:{children:React.ReactNode}) {
  const [user,setUser]=useState<User|null>(null); const [loading,setLoading]=useState(true)
  useEffect(()=>{ if(localStorage.getItem('traffic_token')) api<User>('/api/auth/me').then(setUser).catch(()=>localStorage.removeItem('traffic_token')).finally(()=>setLoading(false)); else setLoading(false) },[])
  async function login(email:string,password:string){ const result=await api<{access_token:string;user:User}>('/api/auth/login',{method:'POST',body:JSON.stringify({email,password})}); localStorage.setItem('traffic_token',result.access_token); setUser(result.user) }
  function logout(){localStorage.removeItem('traffic_token');setUser(null)}
  return <AuthContext.Provider value={{user,loading,login,logout}}>{children}</AuthContext.Provider>
}
export function useAuth(){const value=useContext(AuthContext);if(!value)throw new Error('Auth provider missing');return value}
