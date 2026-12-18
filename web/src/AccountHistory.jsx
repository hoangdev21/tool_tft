import React, {useState} from 'react'
import {Search, CheckCircle2, CircleStop, Activity, AlertCircle, LogOut, UsersRound, Pause, Play} from 'lucide-react'

const groups = ['Tất cả', 'Đang chạy', 'Hoàn tất', 'Đã dừng', 'Lỗi', 'Tạm dừng']
const icons = [null, Activity, CheckCircle2, CircleStop, AlertCircle, Pause]
const hues = [187, 38, 267, 146, 333, 211, 77, 12]
const groupOf = s => s === 'Tạm dừng' ? 5 : s === 'done' ? 2 : s === 'Đã dừng' ? 3 : s.startsWith('Lỗi') ? 4 : 1
const clock = new Intl.DateTimeFormat('vi-VN', {hour:'2-digit', minute:'2-digit'})
const date = new Intl.DateTimeFormat('vi-VN', {day:'2-digit',month:'2-digit',year:'numeric'})

export default function AccountHistory({rows,machines,paused,stopping,onPause}){
  const [filter,setFilter]=useState(0)
  const [query,setQuery]=useState('')
  // Creation order stays fixed even when a run moves up after a match.
  const names=new Map()
  for(const {name} of [...rows].sort((a,b)=>a.id-b.id)){
    if(!names.has(name)) names.set(name,names.size)
  }
  const needle=query.trim().toLowerCase()
  const matches=rows.filter(r=>r.name.toLowerCase().includes(needle)||r.device.includes(needle)).map(row=>{
    const m=machines[row.device]
    if(!row.active||!m?.active||m.name!==row.name||['Đang dừng','Dừng để đăng xuất'].includes(m.status))return row
    if(!m.paused&&(row.status!=='Đang chạy'||m.status==='Đang đăng xuất'))return row
    return {...row,canPause:true,status:paused||m.paused?'Tạm dừng':row.status}
  })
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
        {groups.map((label,i)=>i>=4&&!counts[i]&&filter!==i?null:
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
            <div className="runControls">
              <span className={'runState state'+group}><Icon size={16}/>{row.status}</span>
              {row.canPause&&<button className="historyPause" disabled={paused||stopping}
                title={paused?'Hãy tiếp tục cả nhóm trên thẻ Theo dõi':row.device}
                aria-label={(group===5?'Tiếp tục ':'Tạm dừng ')+row.name+' '+row.device}
                onClick={()=>onPause(row.device)}>
                {group===5?<><Play size={13}/>Tiếp tục</>:<><Pause size={13}/>Tạm dừng</>}
              </button>}
            </div>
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
