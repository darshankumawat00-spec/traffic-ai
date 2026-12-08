import { Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { Layout } from './components/Layout'
import { Login } from './pages/Login'
import { Dashboard } from './pages/Dashboard'
import { Alerts, Cameras, Intersections, TrafficMap, VideoAnalysis } from './pages/Operations'
import { SignalSimulator } from './pages/SignalSimulator'
import { AdminUsers, Analytics, EmergencyMonitor, IntersectionDetail, InformationalPage, LiveMonitoring, Reports } from './pages/Secondary'

function Protected(){const {user,loading}=useAuth();if(loading)return <div className="auth-loading"><span className="spinner"/> Loading secure session…</div>;return user?<Layout/>:<Navigate to="/login" replace/>}
function ShellRoutes(){return <Routes><Route path="/login" element={<Login/>}/><Route path="/register" element={<Login/>}/><Route element={<Protected/>}><Route path="/" element={<Navigate to="/dashboard" replace/>}/><Route path="/dashboard" element={<Dashboard/>}/><Route path="/live-monitoring" element={<LiveMonitoring/>}/><Route path="/traffic-map" element={<TrafficMap/>}/><Route path="/intersections" element={<Intersections/>}/><Route path="/intersections/:id" element={<IntersectionDetail/>}/><Route path="/vehicle-detection" element={<InformationalPage kind="detection"/>}/><Route path="/video-analysis" element={<VideoAnalysis/>}/><Route path="/signal-simulator" element={<SignalSimulator/>}/><Route path="/congestion-analysis" element={<InformationalPage kind="congestion"/>}/><Route path="/traffic-prediction" element={<InformationalPage kind="prediction"/>}/><Route path="/emergency-monitor" element={<EmergencyMonitor/>}/><Route path="/analytics" element={<Analytics/>}/><Route path="/reports" element={<Reports/>}/><Route path="/alerts" element={<Alerts/>}/><Route path="/camera-management" element={<Cameras/>}/><Route path="/settings" element={<InformationalPage kind="settings"/>}/><Route path="/profile" element={<InformationalPage kind="profile"/>}/><Route path="/admin/users" element={<AdminUsers/>}/><Route path="/admin/system-health" element={<InformationalPage kind="health"/>}/></Route><Route path="*" element={<Navigate to="/dashboard" replace/>}/></Routes>}
export default function App(){return <AuthProvider><ShellRoutes/></AuthProvider>}
