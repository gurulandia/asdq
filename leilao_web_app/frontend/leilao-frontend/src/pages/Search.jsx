import { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Listas base
const UFS = ['', 'AC','AL','AM','AP','BA','CE','DF','ES','GO','MA','MG','MS','MT','PA','PB','PE','PI','PR','RJ','RN','RO','RR','RS','SC','SE','SP','TO']
const CATEGORIAS = ['', 'imóveis','veículos','máquinas','eletrônicos','diversos']
const TIPOS = ['', 'judicial','extrajudicial','venda_direta']
const ORIGENS = ['', 'banco','publico','privado']
const ORDENAR = [
  { v:'recentes', t:'Mais recentes' },
  { v:'preco_asc', t:'Menor preço' },
  { v:'preco_desc', t:'Maior preço' },
  { v:'data_asc', t:'Data mais próxima' },
  { v:'data_desc', t:'Data mais distante' },
]

export default function Search() {
  const { token } = useAuth()

  // resultados/estado
  const [leiloes, setLeiloes] = useState([])
  const [loading, setLoading] = useState(false)
  const [msg, setMsg] = useState('')

  // filtros
  const [estado, setEstado] = useState('')
  const [cidade, setCidade] = useState('')
  const [categoria, setCategoria] = useState('')
  const [tipo, setTipo] = useState('')
  const [origem, setOrigem] = useState('')
  const [q, setQ] = useState('')
  const [precoMin, setPrecoMin] = useState('')
  const [precoMax, setPrecoMax] = useState('')
  const [ordenar, setOrdenar] = useState('recentes')

  // paginação
  const [limit, setLimit] = useState(50)
  const [offset, setOffset] = useState(0)
  const [lastBatchCount, setLastBatchCount] = useState(0)

  const montarParams = () => {
    const p = new URLSearchParams()
    if (estado)   p.append('estado', estado)
    if (cidade)   p.append('cidade', cidade)
    if (categoria)p.append('categoria', categoria)
    if (tipo)     p.append('tipo', tipo)
    if (origem)   p.append('origem', origem)
    if (q)        p.append('q', q.trim())
    if (precoMin) p.append('preco_min', String(precoMin).replace(/\./g,'').replace(',', '.'))
    if (precoMax) p.append('preco_max', String(precoMax).replace(/\./g,'').replace(',', '.'))
    if (ordenar)  p.append('ordenar', ordenar)
    p.append('limit', String(limit))
    p.append('offset', String(offset))
    return p
  }

  const buscar = async () => {
    if (!token) { setMsg('Você precisa estar logado!'); return }
    setLoading(true); setMsg('Buscando...')
    try {
      const params = montarParams()
      const res = await fetch(`${API_URL}/leiloes?${params.toString()}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      if (!res.ok) { setLeiloes([]); setMsg(`Erro: ${res.status}`); setLastBatchCount(0); return }
      const data = await res.json()
      setLeiloes(data)
      setLastBatchCount(data.length)
      setMsg(`Encontrados ${data.length} itens${estado ? ` (UF: ${estado})` : ''}`)
    } catch (e) {
      setMsg(`Erro de conexão: ${e.message}`)
      setLastBatchCount(0)
    } finally {
      setLoading(false)
    }
  }

  const limpar = () => {
    setEstado(''); setCidade(''); setCategoria(''); setTipo(''); setOrigem('')
    setQ(''); setPrecoMin(''); setPrecoMax(''); setOrdenar('recentes')
    setOffset(0); setLeiloes([]); setMsg('')
  }

  const paginaAnterior = () => {
    if (offset === 0) return
    setOffset(prev => Math.max(prev - limit, 0))
    setTimeout(buscar, 0)
  }

  const proximaPagina = () => {
    if (lastBatchCount < limit) return
    setOffset(prev => prev + limit)
    setTimeout(buscar, 0)
  }

  return (
    <div style={{ padding: 20, fontFamily: 'Arial, sans-serif' }}>
      <h1 style={{ marginTop: 0 }}>Buscar Leilões</h1>

      {/* filtros */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit,minmax(180px,1fr))',
        gap: 12,
        margin: '12px 0'
      }}>
        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>UF</label>
          <select value={estado} onChange={e=>setEstado(e.target.value)} style={{ width:'100%', padding:8 }}>
            {UFS.map(u => <option key={u} value={u}>{u || 'Todas'}</option>)}
          </select>
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Cidade</label>
          <input value={cidade} onChange={e=>setCidade(e.target.value)} placeholder="Ex.: Betim"
                 style={{ width:'100%', padding:8 }} />
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Categoria</label>
          <select value={categoria} onChange={e=>setCategoria(e.target.value)} style={{ width:'100%', padding:8 }}>
            {CATEGORIAS.map(c => <option key={c} value={c}>{c || 'Todas'}</option>)}
          </select>
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Tipo</label>
          <select value={tipo} onChange={e=>setTipo(e.target.value)} style={{ width:'100%', padding:8 }}>
            {TIPOS.map(t => <option key={t} value={t}>{t || 'Todos'}</option>)}
          </select>
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Origem</label>
          <select value={origem} onChange={e=>setOrigem(e.target.value)} style={{ width:'100%', padding:8 }}>
            {ORIGENS.map(o => <option key={o} value={o}>{o || 'Todas'}</option>)}
          </select>
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Preço mín. (R$)</label>
          <input value={precoMin} onChange={e=>setPrecoMin(e.target.value)} placeholder="ex.: 10000"
                 style={{ width:'100%', padding:8 }} />
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Preço máx. (R$)</label>
          <input value={precoMax} onChange={e=>setPrecoMax(e.target.value)} placeholder="ex.: 50000"
                 style={{ width:'100%', padding:8 }} />
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Texto livre</label>
          <input value={q} onChange={e=>setQ(e.target.value)} placeholder="Ex.: Corolla, apartamento"
                 style={{ width:'100%', padding:8 }} />
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Ordenar</label>
          <select value={ordenar} onChange={e=>setOrdenar(e.target.value)} style={{ width:'100%', padding:8 }}>
            {ORDENAR.map(o => <option key={o.v} value={o.v}>{o.t}</option>)}
          </select>
        </div>

        <div>
          <label style={{ display:'block', fontSize:12, color:'#555' }}>Itens por página</label>
          <select value={limit} onChange={e=>{ setLimit(Number(e.target.value)); setOffset(0) }} style={{ width:'100%', padding:8 }}>
            {[25,50,100,150,200].map(n => <option key={n} value={n}>{n}</option>)}
          </select>
        </div>

        <div style={{ alignSelf:'end', display:'flex', gap:8 }}>
          <button onClick={() => { setOffset(0); buscar() }} disabled={loading || !token}
                  style={{ padding:'10px 16px', background: loading?'#999':'#007bff', color:'#fff', border:'none', borderRadius:4, cursor: loading?'not-allowed':'pointer' }}>
            {loading ? 'Buscando...' : 'Buscar'}
          </button>
          <button onClick={limpar} disabled={loading}
                  style={{ padding:'10px 16px', background:'#eee', color:'#333', border:'1px solid #ccc', borderRadius:4 }}>
            Limpar
          </button>
        </div>
      </div>

      {/* status */}
      {msg && (
        <div style={{ padding:10, marginBottom:12, background:'#e7f3ff', border:'1px solid #b3d9ff', borderRadius:4 }}>
          {msg}
        </div>
      )}

      {/* paginação */}
      <div style={{ display:'flex', gap:8, alignItems:'center', marginBottom:12 }}>
        <button onClick={paginaAnterior} disabled={loading || offset===0}
                style={{ padding:'8px 12px', border:'1px solid #ccc', background:'#fff', borderRadius:4 }}>
          ◀ Anterior
        </button>
        <span style={{ fontSize:13, color:'#555' }}>
          Página {Math.floor(offset/limit)+1} {lastBatchCount < limit && leiloes.length>0 ? '(última)' : ''}
        </span>
        <button onClick={proximaPagina} disabled={loading || lastBatchCount < limit}
                style={{ padding:'8px 12px', border:'1px solid #ccc', background:'#fff', borderRadius:4 }}>
          Próxima ▶
        </button>
      </div>

      {/* resultados */}
      {leiloes.map(l => (
        <div key={l.id} style={{ border:'1px solid #ddd', borderRadius:4, padding:12, marginBottom:10, background:'#f9f9f9' }}>
          <h3 style={{ margin:'0 0 6px 0', color:'#333' }}>{l.titulo}</h3>

          <div style={{ fontSize:14, color:'#666', marginBottom:6 }}>
            {l.cidade && l.estado && <>📍 {l.cidade}/{l.estado} • </>}
            {l.categoria && <>🏷️ {l.categoria} • </>}
            {l.tipo && <>📋 {l.tipo} • </>}
            {typeof l.preco_inicial_num === 'number' && <>💰 R$ {l.preco_inicial_num.toLocaleString('pt-BR',{minimumFractionDigits:2})}</>}
          </div>

          {l.descricao && <p style={{ margin:'0 0 6px 0', color:'#555' }}>{l.descricao}</p>}

          {l.link_detalhes && (
            <div>
              <a href={l.link_detalhes} target="_blank" rel="noopener noreferrer" style={{ color:'#007bff', textDecoration:'none' }}>
                🔗 Ver detalhes
              </a>
            </div>
          )}
        </div>
      ))}

      {/* vazio */}
      {leiloes.length === 0 && !loading && (
        <div style={{ color:'#777', fontSize:14 }}>Nenhum resultado ainda — ajuste filtros e clique “Buscar”.</div>
      )}
    </div>
  )
}
