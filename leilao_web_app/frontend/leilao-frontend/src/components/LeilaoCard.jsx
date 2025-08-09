import { useState } from 'react'
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function LeilaoCard({ item, token, onToggleCompare, compared }) {
  const [fav, setFav] = useState(false)
  const toggleFav = async () => {
    if (!token) return
    const url = `${API_URL}/favorites/${item.id}`
    const res = await fetch(url, { method: fav ? 'DELETE' : 'POST', headers: { Authorization: `Bearer ${token}` } })
    if (res.ok) setFav(!fav)
  }
  return (
    <div style={{ border:'1px solid #ddd', borderRadius:6, padding:12, marginBottom:10, background:'#f9f9f9' }}>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center'}}>
        <h3 style={{margin:0}}>{item.titulo}</h3>
        {item.site_origem && <span style={{fontSize:12,color:'#666'}}>{item.site_origem} {item.verificado && '✅'}</span>}
      </div>
      <div style={{fontSize:14,color:'#666',marginTop:6}}>
        {item.cidade && item.estado && <>📍 {item.cidade}/{item.estado} • </>}
        {item.categoria && <>🏷️ {item.categoria} • </>}
        {item.tipo && <>📋 {item.tipo} • </>}
        {typeof item.preco_inicial_num === 'number' && <>💰 R$ {item.preco_inicial_num.toLocaleString('pt-BR',{minimumFractionDigits:2})}</>}
      </div>
      <div style={{display:'flex',gap:8,marginTop:8}}>
        <button onClick={toggleFav}>{fav ? '★ Favorito' : '☆ Favoritar'}</button>
        <label style={{display:'flex',alignItems:'center',gap:6}}>
          <input type="checkbox" checked={compared} onChange={e=>onToggleCompare(item.id, e.target.checked)} />
          Comparar
        </label>
        {item.link_detalhes && <a href={item.link_detalhes} target="_blank" rel="noreferrer">🔗 Detalhes</a>}
      </div>
    </div>
  )
}
