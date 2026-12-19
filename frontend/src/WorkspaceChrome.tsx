import {useState, type ReactNode} from 'react'
import {Activity, ArrowUpRight, BookOpen, CalendarDays, ChevronLeft, ChevronRight, Heart,
  LayoutDashboard, Leaf, ShieldCheck, Users, Settings} from 'lucide-react'

const nav=[['Overview',LayoutDashboard],['Daily status',Leaf],['Migraine diary',BookOpen],['Calendar',CalendarDays],['Insights',Activity],['Wellness',Leaf],['Early symptoms',Activity],['Trusted contacts',Users],['Caregiver profile',Heart],['Support feedback',BookOpen],['Settings',Settings],['Account',ShieldCheck]] as const;

export function Sidebar({page, navigate, name, fictional, demo, inert, pages}: {
  pages?: readonly string[]
  page: string; navigate: (page:string)=>void; name:string; fictional:boolean; demo:boolean; inert?:boolean
}) {
  const [menuOpen,setMenuOpen] = useState(false)
  return <aside inert={inert}>
    <a className="brand" href="#" onClick={e=>{e.preventDefault();navigate('Overview')}}>
      <span className="brandmark"><Activity size={24}/></span>Migra<span>Mind</span>
    </a>
    <p className="tagline">A little more understanding. A little more ease.</p>
    <p className="nav-label">YOUR SPACE</p>
    <button type="button" className="mobile-menu-toggle secondary" aria-expanded={menuOpen}
      aria-controls="main-navigation" onClick={()=>setMenuOpen(open=>!open)}>{menuOpen?'Close menu':'Menu'}</button>
    <nav id="main-navigation" className="main-navigation" data-open={menuOpen} aria-label="Main navigation">
      {nav.filter(([n])=>!pages || pages.includes(n)).map(([n,Icon])=><button key={n} aria-current={page===n?'page':undefined}
        className={page===n?'active':''} onClick={()=>{navigate(n);setMenuOpen(false)}}>
        <Icon size={20}/>{n}{page===n&&<span className="nav-dot"/>}
      </button>)}
    </nav>
    <div className="sidebar-bottom">
      <div className="privacy"><ShieldCheck size={20}/><div><b>Your space, your story</b>
        <p>{demo?'Synthetic demonstration':'Local workspace'}</p></div></div>
      <div className="avatar-row"><span className="avatar">{name.slice(0,1)}</span>
        <div><b>{name}</b><p>{fictional?'Fictional example':'Personal workspace'}</p></div><Leaf size={18}/></div>
    </div>
  </aside>
}

export function ThemeControl({theme,setTheme}: {theme:'warm'|'dark'; setTheme:(t:'warm'|'dark')=>void}) {
  return <label className="theme-control">Appearance<select aria-label="Color theme" value={theme} onChange={e=>setTheme(e.target.value as 'warm'|'dark')}><option value="warm">Warm Day</option><option value="dark">Gentle Dark</option></select></label>;
}

export function OverviewHero({demoMode,onCheckin}: {demoMode:boolean; onCheckin:()=>void}) {
  return <section className="hero">
    <div>
    <span className="hero-label">
    <Leaf size={15}/> SMALL STEPS, MEANINGFUL PATTERNS</span>
    <h2>Understanding starts<br/>with checking in.</h2>
    <p>Every entry is a little more clarity.<br/>Capture what today feels like, at your own pace.</p>
    <button onClick={onCheckin}>{demoMode?'Explore daily status':'How are you feeling?'} <ArrowUpRight size={18}/>
    </button>
    </div>
    <div className="hero-art" aria-hidden="true">
    <div className="orbit o1"/>
    <div className="orbit o2"/>
    <div className="orbit o3"/>
    <div className="sun-disc"/>
    <Leaf className="hero-leaf" size={100} strokeWidth={.7}/>
    <span className="art-caption">Room to feel. Space to grow.</span>
    </div>
    </section>
}

export function CalendarFrame({month,setMonth,children}: {
  month:Date; setMonth:(date:Date)=>void; children:ReactNode
}) {
  return <><div className="month">
    <h3>{month.toLocaleString('en',{month:'long',year:'numeric'})}</h3>
    <div className="month-controls">
    <button aria-label="Previous month" className="icon" onClick={()=>setMonth(new Date(month.getFullYear(),month.getMonth()-1,1))}>
    <ChevronLeft size={18}/>
    </button>
    <button className="secondary" onClick={()=>setMonth(new Date(new Date().getFullYear(),new Date().getMonth(),1))}>This month</button>
    <button aria-label="Next month" className="icon" onClick={()=>setMonth(new Date(month.getFullYear(),month.getMonth()+1,1))}>
    <ChevronRight size={18}/>
    </button>
    </div>
    </div>
    <div className="calendar">{['M','T','W','T','F','S','S'].map((d,i)=>
    <small key={'w'+i}>{d}</small>)}{children}</div></>
}
