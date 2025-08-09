// src/App.jsx
import { Routes, Route, Link } from 'react-router-dom'
import Home from './pages/Home'
import Search from './pages/Search'
import Favorites from './pages/Favorites'
import Compare from './pages/Compare'
// Se NÃO tiver criado MapView.jsx ainda, comente as duas linhas abaixo:
// import MapView from './pages/MapView'
import Login from './pages/Login'
import Register from './pages/Register'

function Nav() {
  return (
    <nav style={{padding:10, borderBottom:'1px solid #eee', marginBottom:10, display:'flex', gap:12}}>
      <Link to="/">Início</Link>
      <Link to="/search">Buscar</Link>
      <Link to="/favorites">Favoritos</Link>
      <Link to="/compare">Comparar</Link>
      {/* <Link to="/map">Mapa</Link> */}
    </nav>
  )
}

export default function App() {
  return (
    <>
      <Nav />
      <Routes>
        {/* AGORA a raiz "/" mostra a Home (sem redirecionar para /search) */}
        <Route path="/" element={<Home />} />
        <Route path="/search" element={<Search />} />
        <Route path="/favorites" element={<Favorites />} />
        <Route path="/compare" element={<Compare />} />
        {/* <Route path="/map" element={<MapView />} /> */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        {/* Qualquer rota desconhecida volta para a Home */}
        <Route path="*" element={<Home />} />
      </Routes>
    </>
  )
}
