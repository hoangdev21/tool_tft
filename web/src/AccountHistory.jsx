import React, {useState} from 'react'
import {Search, CheckCircle2, CircleStop, Activity, AlertCircle, LogOut, UsersRound} from 'lucide-react'

const groups = ['Tất cả', 'Đang chạy', 'Hoàn tất', 'Đã dừng', 'Lỗi']
const icons = [null, Activity, CheckCircle2, CircleStop, AlertCircle]
const hues = [187, 38, 267, 146, 333, 211, 77, 12]
const groupOf = s => s === 'done' ? 2 : s === 'Đã dừng' ? 3 : s.startsWith('Lỗi') ? 4 : 1
const clock = new Intl.DateTimeFormat('vi-VN', {hour:'2-digit', minute:'2-digit'})
const date = new Intl.DateTimeFormat('vi-VN', {day:'2-digit',month:'2-digit',year:'numeric'})

export default function AccountHistory({rows}){
  const [filter,setFilter]=useState(0)
  const [query,setQuery]=useState('')
  // Creation order stays fixed even when a run moves up after a match.
  const names=new Map()
  for(const {name} of [...rows].sort((a,b)=>a.id-b.id)){
    if(!names.has(name)) names.set(name,names.size)
  }
  const needle=query.trim().toLowerCase()
  const matches=rows.filter(r=>r.name.toLowerCase().includes(needle)||r.device.includes(needle))
  const counts=groups.map((_,i)=>i?matches.filter(r=>groupOf(r.status)===i).length:matches.length)
  const visible=matches.filter(r=>!filter||groupOf(r.status)===filter)
  const totalGames=visible.reduce((sum,r)=>sum+r.games,0)
  const users=new Set(visible.map(r=>r.name)).size
  return <main className="formPage">
    <section className="sheet history" aria-label="Tài khoản">
      <div className="historyTitle">
        <h1>Tài khoản</h1>
        <label className="historySearch"><Search size={17}/>
          <input type="search" aria-label="Tìm tên hoặc cổng máy" placeholder="Tìm tên hoặc cổng máy"
            value={query} onChange={e=>setQuery(e.target.value)}/>
        </label>
      </div>
      <div className="historyFilters" role="group" aria-label="Lọc lượt chạy">
        {groups.map((label,i)=>i===4&&!counts[i]&&filter!==i?null:
          <button key={label} className={'state'+i} aria-pressed={filter===i} onClick={()=>setFilter(i)}>
            {label}<span>{counts[i]}</span>
          </button>)}
      </div>
      <div className="historyColumns" aria-hidden="true">
        <span>STT</span><span>Tên và máy</span><span>Số trận</span><span>Trạng thái</span><span>Cập nhật</span>
      </div>
      <ol className="historyList" key={filter+'-'+needle} aria-label="Các lượt chạy">
        {visible.map((row,i)=>{
          const n=names.get(row.name)
          const hue=n<hues.length?hues[n]:(n*137.508)%360
          const group=groupOf(row.status)
          const Icon=row.status==='Đang đăng xuất'?LogOut:icons[group]
          const updated=new Date(row.updated*1000)
          return <li className="historyRow" key={row.id} style={{'--hue':hue}}>
            <span className="runIndex">{String(i+1).padStart(2,'0')}</span>
            <div className="runName"><b title={row.name}>{row.name}</b><code>{row.device}</code></div>
            <div className="runGames">{row.target?
              <><span><strong>{row.games}</strong> / {row.target} trận</span>
                <progress aria-label={'Tiến độ '+row.name} value={row.games} max={row.target}/></>:
              <span>{row.status==='done'||row.status==='Đang đăng xuất'?'Đã đủ 20/20':'Chưa đặt'}</span>}</div>
            <span className={'runState state'+group}><Icon size={16}/>{row.status}</span>
            <time dateTime={updated.toISOString()}>{clock.format(updated)}<small>{date.format(updated)}</small></time>
          </li>
        })}
        {!visible.length&&<li className="historyEmpty"><UsersRound size={30}/>
          {!rows.length?'Bấm Bắt đầu trên từng máy và dán tên tài khoản để theo dõi tại đây.':'Không có lượt chạy phù hợp.'}</li>}
      </ol>
      <div className="historyTotal" aria-live="polite"><span>{users} tài khoản · {visible.length} lượt</span>
        <span>Đã chơi <strong>{totalGames}</strong> trận</span></div>
    </section>
  </main>
}
