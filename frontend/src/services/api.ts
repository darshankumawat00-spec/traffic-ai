const API = import.meta.env.VITE_API_URL || ''
export class ApiError extends Error { status:number; constructor(message:string,status:number){ super(message); this.status=status } }
export async function api<T>(path:string, options:RequestInit={}) : Promise<T> {
  const token = localStorage.getItem('traffic_token')
  const headers = new Headers(options.headers)
  if (!(options.body instanceof FormData)) headers.set('Content-Type','application/json')
  if (token) headers.set('Authorization',`Bearer ${token}`)
  let response:Response
  try { response = await fetch(`${API}${path}`,{...options,headers}) } catch { throw new ApiError('Cannot reach the API. Start the backend at https://traffic-ai-ijhe.onrender.com and retry.',0) }
  if (!response.ok) { let message = `Request failed (${response.status})`; try { const body = await response.json(); message = body.detail || message } catch {} throw new ApiError(message,response.status) }
  if (response.status===204) return undefined as T
  return response.json() as Promise<T>
}
export const apiBase = API
