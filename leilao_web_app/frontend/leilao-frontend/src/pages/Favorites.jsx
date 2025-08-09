import { useEffect, useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import LeilaoCard from '../components/LeilaoCard'
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function Favorites(){
  const { token } = useAuth()
  const [items, setItems] = useState([])
  useEffect(() => {
    const load = async () => {
      const res = await fetch(`${API_URL}/favorites`, { headers: { Authorization: `Bearer ${token}` }})
      if (res.ok) setItems(await res.json())
    }
    if (token) load()
  }, [token])
  return <div style={{padding:20}}>
    <h1>Favoritos</h1>
    {items.map(i => <LeilaoCard key={i.id} item={i} token={token} onToggleCompare={()=>{}} compared={false} />)}
    {!items.length && <div>Nenhum favorito.</div>}
  </div>
}
