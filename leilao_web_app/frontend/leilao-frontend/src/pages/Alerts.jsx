import { useEffect, useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function Alerts(){
  const { token } = useAuth()
  const [list, setList] = useState([])
  const [form, setForm] = useState({ nome:'Minhas buscas', filtros:{ categoria:'imóveis', estado:'MG' }, frequencia:'daily', email:'', ativo:true })

  const load = async () => {
    const res = await fetch(`${API_URL}/alerts`, { headers: { Authorization: `Bearer ${token}` }})
    if (res.ok) setList(await res.json())
  }
  useEffect(() => { if (token) load() }, [token])

  const save = async () => {
    const res = await fetch(`${API_URL}/alerts`, {
      method:'POST',
      headers: { 'Content-Type':'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ ...form })
    })
    if (res.ok) { setForm({ ...form, nome:'', filtros:{}, email:'' }); load() }
  }

  return <div style={{padding:20}}>
    <h1>Alertas</h1>
    <div style={{display:'flex',gap:8,flexWrap:'wrap', marginBottom:12}}>
      <input placeholder="Nome" value={form.nome} onChange={e=>setForm(f=>({...f, nome:e.target.value}))}/>
      <input placeholder='email (opcional)' value={form.email} onChange={e=>setForm(f=>({...f, email:e.target.value}))}/>
      <select value={form.frequencia} onChange={e=>setForm(f=>({...f, frequencia:e.target.value}))}>
        <option value="daily">Diário</option><option value="weekly">Semanal</option>
      </select>
      <button onClick={save}>Salvar alerta</button>
    </div>
    <pre style={{background:'#f5f5f5',padding:10}}>
      Exemplo de filtros JSON: {"{"}"categoria":"imóveis","estado":"MG","preco_max":200000{"}"}
    </pre>
    <ul>
      {list.map(r => <li key={r.id}><b>{r.nome}</b> — {r.frequencia} — {r.ativo ? 'ativo' : 'inativo'}</li>)}
    </ul>
  </div>
}
