import { motion } from 'framer-motion'
import { AlertTriangle, ArrowDownRight, ArrowUpRight, WifiOff } from 'lucide-react'
import type { ReactNode } from 'react'

export function DemoTag(){return <span className="demo-tag"><span/> DEMO DATA</span>}
export function PageHeading({eyebrow,title,sub,action}:{eyebrow?:string;title:string;sub?:string;action?:ReactNode}){return <div className="page-heading"><div><div className="eyebrow">{eyebrow||'TRAFFIC INTELLIGENCE'}</div><h1>{title}</h1>{sub&&<p>{sub}</p>}</div>{action}</div>}
export function Panel({title,sub,action,children,className=''}:{title?:string;sub?:string;action?:ReactNode;children:ReactNode;className?:string}){return <section className={`panel ${className}`}>{(title||sub||action)&&<header className="panel-head"><div>{title&&<h3>{title}</h3>}{sub&&<p>{sub}</p>}</div>{action}</header>}{children}</section>}
export function Loading(){return <div className="loading"><span className="spinner"/> Loading traffic data…</div>}
export function ErrorState({message,retry}:{message:string;retry?:()=>void}){return <div className="error-state"><WifiOff size={20}/><div><b>Could not load this view</b><p>{message}</p>{retry&&<button className="button small" onClick={retry}>Retry</button>}</div></div>}
export function StatCard({label,value,unit,delta,icon:Icon,tone='blue'}:{label:string;value:string|number;unit?:string;delta?:string;icon:any;tone?:string}){return <motion.div className="stat-card" initial={{opacity:0,y:10}} animate={{opacity:1,y:0}}><div className={`stat-icon ${tone}`}><Icon size={19}/></div><div className="stat-copy"><span>{label}</span><strong>{value}<small>{unit}</small></strong>{delta&&<em className={delta.startsWith('+')?'up':'down'}>{delta.startsWith('+')?<ArrowUpRight size={13}/>:<ArrowDownRight size={13}/>} {delta}</em>}</div></motion.div>}
export function EmptyState({title,body}:{title:string;body:string}){return <div className="empty-state"><AlertTriangle size={22}/><b>{title}</b><span>{body}</span></div>}
export function DensityPill({level}:{level:string}){return <span className={`density-pill ${level.toLowerCase()}`}>{level}</span>}
