// src/pages/Register.jsx
import { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useNavigate, Link } from 'react-router-dom'

export default function Register(){
  const { register } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [msg, setMsg] = useState('')

  const onSubmit = async (e) => {
    e.preventDefault()
    setMsg('Criando...')
    const r = await register(email, username, password)
    if (r.success) { nav('/search'); }
    else { setMsg(r.error || 'Falha no cadastro') }
  }

  return (
    <div style={{padding:20, maxWidth:420}}>
      <h1>Criar conta</h1>
      <form onSubmit={onSubmit} style={{display:'grid', gap:10}}>
        <input placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)} />
        <input placeholder="Nome de usuário" value={username} onChange={e=>setUsername(e.target.value)} />
        <input placeholder="Senha" type="password" value={password} onChange={e=>setPassword(e.target.value)} />
        <button type="submit">Cadastrar</button>
      </form>
      {msg && <div style={{marginTop:10, color:'#555'}}>{msg}</div>}
      <div style={{marginTop:10}}>
        <Link to="/login">Já tenho conta</Link>
      </div>
    </div>
  )
}
