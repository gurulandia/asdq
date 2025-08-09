import { useEffect, useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function Compare() {
  const { token } = useAuth()
  const [items, setItems] = useState([])
  const ids = (localStorage.getItem('compare_ids') || '').split(',').filter(Boolean)

  useEffect(() => {
    const load = async () => {
      if (!ids.length) return
      const res = await fetch(`${API_URL}/leiloes/batch?ids=${ids.join(',')}`, { headers: { Authorization: `Bearer ${token}` } })
      if (res.ok) setItems(await res.json())
    }
    if (token) load()
  }, [token])

  if (!ids.length) return <div style={{padding:20}}>Nenhum item selecionado para comparar.</div>

  return (
    <div style={{padding:20, overflowX:'auto'}}>
      <div style={{display:'grid', gridTemplateColumns:`repeat(${items.length}, minmax(260px, 1fr))`, gap:12}}>
        {items.map(i => (
          <div key={i.id} style={{border:'1px solid #ddd', borderRadius:6, padding:12}}>
            <h3 style={{marginTop:0}}>{i.titulo}</h3>
            <div style={{fontSize:14, color:'#666'}}>
              {i.cidade && i.estado && <>📍 {i.cidade}/{i.estado}<br/></>}
              {i.categoria && <>🏷️ {i.categoria}<br/></>}
              {i.tipo && <>📋 {i.tipo}<br/></>}
              {typeof i.preco_inicial_num === 'number' && <>💰 R$ {i.preco_inicial_num.toLocaleString('pt-BR',{minimumFractionDigits:2})}<br/></>}
              {i.link_detalhes && <a href={i.link_detalhes} target="_blank" rel="noreferrer">🔗 Detalhes</a>}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
