import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource/instrument-serif/400.css'
import '@fontsource/instrument-serif/400-italic.css'
import './stil.css'
import Uygulama from './Uygulama'

const kok = document.getElementById('kok')
if (!kok) throw new Error('#kok bulunamadı')
createRoot(kok).render(
  <StrictMode>
    <Uygulama />
  </StrictMode>,
)
