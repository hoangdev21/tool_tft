import React, {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Field,FieldLabel} from '@ui-sdk/react/field'
import {GlassButton, GlassActionButton, GlassButtonGroup, GlassButtonGroupItem, GlassButtonGroupSeparator, GlassTabs} from '@/components/liquid-glass'
import {GlassInput} from '@/components/liquid-glass/glass-input'
import {GlassDialog, GlassDialogContent, GlassDialogTitle, GlassDialogDescription, GlassDialogFooter, GlassDialogClose, createConfirm} from '@/components/liquid-glass/glass-dialog'
import {Monitor, Sun, Moon, ScanLine, Settings2, UsersRound, Play, Pause, Square, Copy, Maximize2, Minimize2, ChevronRight, ChevronLeft, Terminal, FolderOpen, Target, Plus, RotateCw, Save, Laptop} from 'lucide-react'
import '@fontsource-variable/inter'
import './style.css'
import lake from './lake.png'

const pages = [
  {value:'monitor', label:'Theo dõi', icon:<Monitor/>},
  {value:'settings', label:'Cấu hình', icon:<Settings2/>},
  {value:'accounts', label:'Tài khoản', icon:<UsersRound/>},
]
const modes = [['dark','Tối',Moon],['light','Sáng',Sun],['system','Hệ thống',Laptop]]
const accent='bg-[#ffdbad] text-[#282019]'
const panelButton='bg-[#e7f0f5] text-[#183344] dark:bg-[#334853] dark:text-white'
const stamp=()=>new Date().toTimeString().slice(0,8)
const pad=n=>String(n).padStart(2,'0')
const bridge=new Promise(resolve=>new QWebChannel(window.qt.webChannelTransport, channel=>resolve(channel.objects.bot)))
async function rpc(op,data={}){
  const api=await bridge
  const raw=await new Promise(resolve=>api.request(JSON.stringify({op,...data}),resolve))
  const result=JSON.parse(raw)
  if(result.error) throw new Error(result.error)
  return result.value
}
function mark(){
  return <svg width="32" height="36" viewBox="0 0 32 36" fill="none" aria-hidden="true">
    <path d="M16 1 30 17 16 34 2 17Z" stroke="#ffe1b9" strokeWidth="1.8" strokeLinejoin="round"/>
    <path d="M16 1 10 17 16 34 22 17Z" fill="#ffe1b9"/><path d="M2 17h28" stroke="#ffe1b9" strokeWidth="1.5"/>
  </svg>
}
function TextField({name,title,value,onChange,type='text',...props}){
  return <Field name={name} className="field">
    <FieldLabel>{title}</FieldLabel>
    <GlassInput className="w-full" value={value} type={type} onValueChange={onChange} autoComplete="off"
      clearable={false} clearLabel="Xóa" {...props}/>
  </Field>
}
function IconAction({title,children,...props}){
  return <GlassButtonGroupItem aria-label={title} title={title} {...props}>{children}</GlassButtonGroupItem>
}
function LogPane({device, number, data, focus, toggle, notify, paused, stopping}){
  const log=useRef(null), follow=useRef(true)
  useEffect(()=>{
    if(follow.current)log.current.scrollTop=log.current.scrollHeight
  },[data.lines])
  async function copy(){
    try{
      await rpc('copy',{text:data.lines.map(l=>l.time+'  '+l.text).join('\n')})
      notify('Đã sao chép nhật ký Máy '+pad(number)+'.')
    }catch(e){notify(e.message)}
  }
  const status=data.active&&stopping?'Đang dừng':data.active&&paused?'Tạm dừng':data.status
  const tone={'Đang chạy':'active',done:'active','Lỗi':'error','Tạm dừng':'waiting','Chờ đăng nhập':'waiting','Chờ đăng xuất':'waiting'}[status]||''
  async function acknowledge(){
    try{await rpc('ack',{device,gate:data.gate})}catch(e){notify(e.message)}
  }
  return <section className="device" aria-label={'Máy '+number}>
    <div className="deviceHead">
      <div className="machine"><span className="machineIcon"><Terminal size={18}/></span>
      <div><h2>Máy {pad(number)}</h2><code>{device}</code></div></div>
      <GlassButtonGroup aria-label={'Nhật ký máy '+number} material="tinted" className={panelButton} size="sm">
        <IconAction title="Sao chép nhật ký" disabled={!data.lines.length} onClick={copy}><Copy/></IconAction>
        <GlassButtonGroupSeparator/>
        <IconAction title={focus?'Thu nhỏ':'Phóng to'} onClick={toggle}>{focus?<Minimize2/>:<Maximize2/>}</IconAction>
      </GlassButtonGroup>
    </div>
    {data.name&&<div className="assignment">
      <span title={data.name}>{data.number}/{data.total} · <b>{data.name}</b></span>
      {data.gate&&<GlassButton size="sm" material="tinted" className={accent} disabled={paused||stopping}
        onClick={acknowledge}>{data.status==='Chờ đăng xuất'?'Đã đăng xuất':'Đúng tài khoản'}</GlassButton>}
    </div>}
    <div className="progress"><span className={'status '+tone}><i/>{status}</span><span><b>{data.games}</b> / {data.limit} trận</span></div>
    <div className="rail"><div style={{width:100*data.games/data.limit+'%'}}/></div>
    <div className="console" ref={log} role="log" tabIndex={0} onScroll={e=>{
      const el=e.currentTarget; follow.current=el.scrollHeight-el.clientHeight-el.scrollTop<16
    }}>
      {!data.lines.length&&<div className="quiet">Chờ bắt đầu phiên chạy<span className="caret"/></div>}
      {data.lines.map(line=><div key={line.id} className="entry"><time>{line.time}</time>
        <span className={/^(Đã|done)/.test(line.text)?'success':/^Lỗi/.test(line.text)?'error':/^(Chưa|Chờ|Tạm|Không)/.test(line.text)?'waiting':''}>{line.text}</span>
      </div>)}
    </div>
  </section>
}
let sequence=0
function append(data,text,time=stamp()){
  return {...data,lines:[...data.lines.slice(-1499),{text,time,id:++sequence}]}
}
function capacity(){
  return (innerWidth>=925?2:1)*(innerHeight>=684?2:1)
}
function App(){
  const [page,setPage]=useState('monitor'),[mode,setMode]=useState('dark')
  const [cfg,setCfg]=useState({gioi_han_tran:'20',confirm_account:false,adb:'',ports:'',threshold_normal:'0.75',threshold_thoat:'0.65',x_thoat:'1072',y_thoat:'536'})
  const [devices,setDevices]=useState([]),[machines,setMachines]=useState({})
  const [notice,setNotice]=useState('Chưa kết nối'),[scanning,setScanning]=useState(false)
  const [focus,setFocus]=useState(null),[offset,setOffset]=useState(0),[size,setSize]=useState(capacity)
  const [ask]=useState(()=>createConfirm()),[ready,setReady]=useState(false)
  const [accounts,setAccounts]=useState(null),[user,setUser]=useState('')
  const [fileInfo,setFileInfo]=useState({readonly:false,count:0})
  const [roster,setRoster]=useState({count:0,completed:0}),[dirty,setDirty]=useState(false)
  const [paused,setPaused]=useState(false),[stopping,setStopping]=useState(false)
  const [scanError,setScanError]=useState(''),[dirtyScan,setDirtyScan]=useState(false)
  const pending=useRef(null),starting=useRef(false)
  const limit=Number(cfg.gioi_han_tran),valid=/^[0-9]{1,9}$/.test(cfg.gioi_han_tran)&&limit>0
  const active=devices.filter(d=>machines[d]?.active)
  const busy=active.length>0
  const locked=busy||scanning
  const count=Math.ceil(devices.length/size),index=Math.min(Math.floor(offset/size),Math.max(0,count-1))
  const shown=focus?[focus]:devices.slice(index*size,(index+1)*size)
  const limitRef=useRef(20)
  if(valid)limitRef.current=limit
  function modify(device,fn){setMachines(old=>({...old,[device]:fn(old[device])}))}
  useEffect(()=>{
    const onResize=()=>setSize(capacity()),onKey=e=>{if(e.key==='Escape')setFocus(null)}
    window.addEventListener('resize',onResize);window.addEventListener('keydown',onKey)
    return ()=>{window.removeEventListener('resize',onResize);window.removeEventListener('keydown',onKey)}
  },[])
  useEffect(()=>{
    const scheme=matchMedia('(prefers-color-scheme: light)')
    const apply=()=>document.documentElement.dataset.theme=mode==='system'?(scheme.matches?'light':'dark'):mode
    apply();scheme.addEventListener('change',apply)
    return ()=>scheme.removeEventListener('change',apply)
  },[mode])
  useEffect(()=>{
    function receive(raw){
      const e=JSON.parse(raw)
      if(e.kind==='devices'){
        setScanning(false);setFocus(null);setOffset(0)
        setDevices(e.devices)
        setMachines(old=>Object.fromEntries(e.devices.map(d=>[d,old[d]||{games:0,limit:limitRef.current,status:'Sẵn sàng',lines:[]}])))
        const error=e.error||(!e.devices.length?'Chưa thấy thiết bị. Hãy kiểm tra ADB rồi quét lại.':'')
        setScanError(error);setDirtyScan(false)
        setNotice(error||'Đã kết nối '+e.devices.length+' máy')
        if(error)pending.current?.reject(new Error(error))
        else pending.current?.resolve()
        pending.current=null
      }else if(e.kind==='start'){
        setPaused(false);setStopping(false)
        setRoster({count:e.total,completed:e.completed})
        setMachines(old=>Object.fromEntries(e.devices.map(d=>{
          const working=e.assigned.includes(d)
          return [d,append({...old[d],games:0,limit:e.limit,name:null,gate:null,active:working,
            status:working?'Đang chạy':'Không có lượt'},working?'Đang kiểm tra tiến độ đã lưu…':'Không còn tài khoản để phân cho máy này.')]
        })))
        setNotice('Điều khiển tất cả máy')
      }else if(e.kind==='account'){
        modify(e.device,m=>({...m,name:e.name,number:e.number,total:e.total,games:e.games,status:'Nhận tài khoản',gate:null}))
      }else if(e.kind==='phase'){
        modify(e.device,m=>({...m,status:e.status,gate:e.gate}))
      }else if(e.kind==='completed'){
        setRoster(r=>({...r,completed:Math.max(r.completed,e.completed)}))
      }else if(e.kind==='log'){
        modify(e.device,m=>append({...m,games:e.games??m.games},e.text,e.time))
      }else if(e.kind==='end'){
        modify(e.device,m=>({...m,status:e.status,gate:null,active:false}))
        setNotice(e.device+' · '+e.status)
      }
    }
    bridge.then(api=>api.update.connect(receive))
    rpc('ready').then(async r=>{
      setCfg(c=>({...c,adb:r.adb,gioi_han_tran:String(r.limit)}));setReady(true)
      const info=await rpc('plan',{limit:r.limit});setRoster({...info,completed:0})
    }).catch(e=>setNotice(e.message))
  },[])
  function update(key,value){
    setCfg(old=>({...old,[key]:value}))
    if(['adb','ports'].includes(key))setDirtyScan(true)
    if(key==='gioi_han_tran'&&Number(value)>0)setMachines(old=>Object.fromEntries(Object.entries(old).map(([d,m])=>[d,m.games?m:{...m,limit:Number(value)}])))
  }
  async function navigate(next){
    if(next==='accounts'&&!dirty&&!user.trim()){
      try{
        const {text,count,readonly}=await rpc('scan_accounts')
        setAccounts(text);setFileInfo({readonly,count})
        if(!busy)setRoster(r=>r.count===count?r:{count,completed:0})
        setNotice('Đã quét '+count+' tài khoản trong acc.txt.')
      }catch(e){setNotice(e.message);return}
    }
    setPage(next)
  }
  function scan(){
    if(locked||pending.current||!ready)return
    setScanning(true);setNotice('Đang quét ADB…');setScanError('');setPage('monitor')
    return new Promise((resolve,reject)=>{
      pending.current={resolve,reject}
      rpc('scan',{adb:cfg.adb,ports:cfg.ports}).catch(e=>{
        pending.current=null;setScanning(false);setScanError(e.message);setNotice(e.message);reject(e)
      })
    })
  }
  const settingsOK=valid&&['threshold_normal','threshold_thoat'].every(k=>Number(cfg[k])>=.1&&Number(cfg[k])<=1)&&['x_thoat','y_thoat'].every(k=>/^-?\d+$/.test(cfg[k]))
  async function start(){
    if(locked||starting.current||!devices.length)return
    if(dirty||user.trim()){setPage('accounts');setNotice('Lưu acc.txt trước khi chạy.');return}
    if(!settingsOK||dirtyScan){setPage('settings');setNotice(dirtyScan?'Hãy quét lại sau khi thay đổi kết nối.':'Kiểm tra lại cấu hình.');return}
    starting.current=true
    try{
      const info=await rpc('plan',{limit})
      setRoster({...info,completed:0})
      if(await ask())await rpc('start',{confirmed:true,config:cfg,devices,signature:info.signature})
      else setNotice('Đã hủy. Bot chưa chạy.')
    }catch(e){setNotice(e.message)}finally{starting.current=false}
  }
  async function control(op){
    try{
      const result=await rpc(op)
      const status=op==='stop'?'Đang dừng':result?'Tạm dừng':'Đang chạy'
      setPaused(op==='pause'&&result);setStopping(op==='stop')
      for(const d of active)modify(d,m=>m.active?append(m,status):m)
      setNotice(status+' trên '+active.length+' máy')
    }catch(e){setNotice(e.message)}
  }
  async function save(text){
    try{
      const count=await rpc('save',{text})
      setAccounts(text);setDirty(false);setRoster({count,completed:0})
      setNotice('Đã lưu '+count+' tài khoản vào acc.txt.');return true
    }
    catch(e){setNotice(e.message);return false}
  }
  function editName(value){
    setUser(value)
    const changed=dirty||!!value.trim()
    rpc('dirty',{value:changed})
  }
  async function saveNames(){
    const name=user.trim()
    if(name.startsWith('#')){setNotice('Tên bắt đầu bằng # sẽ được coi là ghi chú.');return}
    const text=name?(accounts.trimEnd()?accounts.trimEnd()+'\n':'')+name:accounts
    if(await save(text))setUser('')
  }
  function input(key,title,props={}){
    return <TextField name={key} title={title} value={cfg[key]} disabled={locked} onChange={v=>update(key,v)} {...props}/>
  }
  const home=page==='monitor'&&!devices.length
  return <div className={'shell '+(home?'home':'work')}>
    <img className="scene" src={lake} alt=""/><div className="shade"/>
    <header>
      <div className="brand">{mark()}TFT Auto Bot</div>
      <GlassTabs aria-label="Điều hướng" value={page} onValueChange={navigate} options={pages}
        className="bg-white/85! dark:bg-slate-950/45! dark:[&_button]:text-slate-100! [&_button]:text-slate-800!" highlightClassName="bg-white dark:bg-[#435d6a]"/>
      <div className="themes"><GlassButtonGroup aria-label="Giao diện" material="clear">
        {modes.map(([id,label,Icon])=><IconAction key={id} title={label} aria-pressed={mode===id} onClick={()=>setMode(id)}><Icon/></IconAction>)}
      </GlassButtonGroup></div>
    </header>
    {home&&<main className="welcome">
      <div className="hero">
        <h1>Kết nối giả lập</h1>
        <p>Mở MuMu hoặc LDPlayer và bật ADB để theo dõi từng máy trong một cửa sổ.</p>
        <div className="scanRow">
          <GlassActionButton size="lg" material="tinted" className={accent} disabled={!ready}
            icon={<ScanLine/>} onAction={scan} pendingLabel="Đang quét" successLabel="Đã kết nối" errorLabel="Quét lại" resetAfter={1400}>
            Quét thiết bị
          </GlassActionButton>
          <GlassButton size="lg" material="clear" onClick={()=>navigate('settings')} icon={<Settings2/>} iconPosition="start">Cấu hình ADB</GlassButton>
        </div>
        {scanError&&<p className="scanError" role="alert">{scanError}</p>}
      </div>
    </main>}
    {page==='monitor'&&devices.length>0&&<main className="dashboard">
      <div className="tools">
        <h1>{devices.length} máy <small>{roster.count?'· '+roster.completed+'/'+roster.count+' tài khoản':busy?'· '+active.length+(paused?' tạm dừng':stopping?' đang dừng':' đang chạy'):'đã kết nối'}</small></h1>
        <div className="actions">
          <GlassButton disabled={locked} icon={<RotateCw/>} iconPosition="start" onClick={()=>scan()?.catch(()=>{})}>{scanning?'Đang quét':'Quét lại'}</GlassButton>
          <GlassButtonGroup aria-label="Điều khiển bot" material="clear">
            <IconAction title={paused?'Tiếp tục':'Tạm dừng'} disabled={!busy||stopping} onClick={()=>control('pause')}>{paused?<Play/>:<Pause/>}</IconAction>
            <GlassButtonGroupSeparator/>
            <IconAction title="Dừng" disabled={!busy||stopping} onClick={()=>control('stop')}><Square/></IconAction>
          </GlassButtonGroup>
          <GlassButton material="tinted" className={accent} disabled={locked} icon={<Play/>} iconPosition="start" onClick={start}>Bắt đầu</GlassButton>
        </div>
      </div>
      <div className={'terminals n'+shown.length}>
        {shown.map(d=><LogPane key={d} device={d} number={devices.indexOf(d)+1} data={machines[d]} focus={focus===d} paused={paused} stopping={stopping}
          toggle={()=>{setOffset(devices.indexOf(d));setFocus(focus?null:d)}} notify={setNotice}/>)}
      </div>
    </main>}
    {page==='settings'&&<main className="formPage">
      <section className="sheet">
        <div className="sheetHead"><h1>Cấu hình</h1>
        <GlassButton material="tinted" className={accent} disabled={locked} onClick={()=>scan()?.catch(()=>{})} icon={<ScanLine/>} iconPosition="start">Quét thiết bị</GlassButton></div>
        <div className="fields">
          {input('gioi_han_tran',roster.count?'Số trận mỗi tài khoản':'Số trận mỗi máy',{inputMode:'numeric'})}
          {input('ports','Cổng MuMu',{placeholder:'Tự quét hoặc nhập 16416, 16448'})}
          <div className="path">{input('adb','Đường dẫn ADB')}
            <GlassButton material="tinted" className={panelButton} disabled={locked} icon={<FolderOpen/>} iconPosition="start" onClick={async()=>{const p=await rpc('browse');if(p)update('adb',p)}}>Chọn tệp</GlassButton>
          </div>
          {input('threshold_normal','Ngưỡng nhận diện')}{input('threshold_thoat','Ngưỡng nút thoát')}
          {input('x_thoat','Tọa độ X dự phòng')}{input('y_thoat','Tọa độ Y dự phòng')}
        </div>
        <p className="helper">{locked?'Có thể chỉnh cấu hình khi bot dừng và quét xong.':!settingsOK?'Nhập số trận nguyên dương, ngưỡng từ 0.1 đến 1 và tọa độ nguyên.':dirtyScan?'Đã thay đổi kết nối. Quét lại để cập nhật danh sách máy.':'Thay đổi áp dụng cho lần chạy tiếp theo.'}</p>
      </section>
    </main>}
    {page==='accounts'&&<main className="formPage"><section className="sheet account">
      <div className="sheetHead"><h1>Tài khoản · acc.txt</h1>
        {fileInfo.readonly?
          <GlassButton material="tinted" className={accent} disabled={locked} icon={<RotateCw/>} iconPosition="start" onClick={()=>navigate('accounts')}>Quét lại</GlassButton>:
          <GlassButton material="tinted" className={accent} disabled={locked} icon={<Save/>} iconPosition="start" onClick={saveNames}>Lưu danh sách</GlassButton>}
      </div>
      <p className="helper">{fileInfo.readonly?
        fileInfo.count+' tài khoản · Chỉ lấy tên trước dấu cách hoặc Tab đầu tiên. Sửa acc.txt rồi bấm Quét lại. Bạn đăng nhập trực tiếp trong Riot. Máy tự đăng xuất sau khi đủ trận.':
        'Mỗi dòng một tên viết liền, không ghi mật khẩu. Mỗi máy nhận một tên riêng. Bạn đăng nhập trực tiếp trong Riot. Khi đủ trận, máy đăng xuất rồi nhận tên tiếp theo. Để trống để chạy tài khoản đang mở.'}</p>
      <label className="confirmAccount">
        <input type="checkbox" id="confirm-account" disabled={locked} checked={cfg.confirm_account}
          onChange={e=>update('confirm_account',e.target.checked)}/>
        Chờ tôi xác nhận đúng tài khoản trên từng máy khi chạy danh sách
      </label>
      {!fileInfo.readonly&&<div className="accountFields">
        <TextField title="Tên hiển thị hoặc nhãn tài khoản" name="username" value={user} disabled={locked} onChange={editName}/>
        <GlassButton material="tinted" className={panelButton} disabled={locked||!user.trim()} icon={<Plus/>} iconPosition="start" onClick={saveNames}>Thêm</GlassButton>
      </div>}
      <textarea aria-label="Danh sách tài khoản" readOnly={locked||fileInfo.readonly} spellCheck={false} value={accounts} onChange={e=>{setAccounts(e.target.value);setDirty(true);rpc('dirty',{value:true})}}/>
    </section></main>}
    <footer>
      <div className="notice" role="status"><i className={busy?'live':''}/><span title={notice}>{notice}</span></div>
      {page==='monitor'&&count>1&&!focus&&<div className="pages">
        <GlassButton size="sm" aria-label="Trang trước" disabled={!index} onClick={()=>setOffset((index-1)*size)} icon={<ChevronLeft/>}/>
        {index+1} / {count}
        <GlassButton size="sm" aria-label="Trang sau" disabled={index+1===count} onClick={()=>setOffset((index+1)*size)} icon={<ChevronRight/>}/>
      </div>}
      <GlassButton material="clear" icon={<Target/>} iconPosition="start" onClick={()=>navigate('settings')}>{valid?limit+(roster.count?' trận / tài khoản':' trận / máy'):'Kiểm tra số trận'}</GlassButton>
    </footer>
    <GlassDialog alert controller={ask.controller}>
      <GlassDialogContent dim={0.42}>
        <GlassDialogTitle>{roster.count?'Chạy theo acc.txt?':'Chạy bot trên '+devices.length+' máy?'}</GlassDialogTitle>
        <GlassDialogDescription>{roster.count?
          roster.count+' tài khoản, '+limit+' trận mỗi tài khoản. Bạn đăng nhập Riot.'+
          (cfg.confirm_account?' Mỗi máy chờ bạn xác nhận đúng tài khoản.':'')+' Bot sẽ đăng xuất sau khi đủ trận.':
          'acc.txt trống. Mỗi máy chạy tài khoản đang mở với mục tiêu '+limit+' trận.'}</GlassDialogDescription>
        <div className="min-h-0 overflow-y-auto max-h-32 text-center font-mono text-xs">{devices.map(d=><div key={d}>{d}</div>)}</div>
        <GlassDialogFooter>
          <GlassDialogClose>Hủy</GlassDialogClose>
          <GlassDialogClose variant="solid" value="confirm">Bắt đầu</GlassDialogClose>
        </GlassDialogFooter>
      </GlassDialogContent>
    </GlassDialog>
  </div>
}

createRoot(document.getElementById('root')).render(<App/>)
