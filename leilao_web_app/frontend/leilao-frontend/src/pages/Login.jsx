// src/pages/Login.jsx
import { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useNavigate, Link } from 'react-router-dom'

export default function Login(){
  const { login } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [msg, setMsg] = useState('')

  const onSubmit = async (e) => {
    e.preventDefault()
    setMsg('Entrando...')
    const r = await login(email, password)
    if (r.success) { nav('/search'); }
    else { setMsg(r.error || 'Falha no login') }
  }

  return (
    <div style={{padding:20, maxWidth:420}}>
      <h1>Entrar</h1>
      <form onSubmit={onSubmit} style={{display:'grid', gap:10}}>
        <input placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)} />
        <input placeholder="Senha" type="password" value={password} onChange={e=>setPassword(e.target.value)} />
        <button type="submit">Entrar</button>
      </form>
      {msg && <div style={{marginTop:10, color:'#555'}}>{msg}</div>}
      <div style={{marginTop:10}}>
        <Link to="/register">Criar conta</Link>
      </div>
    </div>
  )
}
