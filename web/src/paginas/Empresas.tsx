import { useDeferredValue, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router';
import { CartaoEmpresa } from '../componentes/empresas/CartaoEmpresa';
import { Esqueleto } from '../componentes/Esqueleto';
import { useEmpresas } from '../hooks/useEmpresas';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';
import {
  contarAreas,
  filtrarEmpresas,
  filtrosDaUrl,
  ordenarPorNome,
  urlDosFiltros,
  type Filtros,
} from '../lib/empresas';
import '../styles/empresas.css';

function ListaCarregando() {
  return (
    <ul className="grade-empresas" aria-label="Carregando empresas" aria-busy="true">
      {Array.from({ length: 6 }, (_, i) => (
        <li key={i} className="cartao-empresa">
          <Esqueleto altura="48px" largura="48px" />
          <Esqueleto altura="1.3rem" largura="70%" />
          <Esqueleto altura="1rem" largura="90%" />
        </li>
      ))}
    </ul>
  );
}

function resumoDosResultados(total: number, filtrados: number): string {
  if (filtrados === total) return `${total.toLocaleString('pt-BR')} empresas`;
  const plural = filtrados === 1 ? 'empresa encontrada' : 'empresas encontradas';
  return `${filtrados.toLocaleString('pt-BR')} ${plural} de ${total.toLocaleString('pt-BR')}`;
}

export function Empresas() {
  useTituloDaPagina('Empresas');
  const { empresas, carregando, erro } = useEmpresas();
  const [parametros, setParametros] = useSearchParams();
  const filtros = filtrosDaUrl(parametros);
  const { area, comVagas } = filtros;
  const [busca, setBusca] = useState(filtros.busca);
  const buscaAdiada = useDeferredValue(busca);

  const ordenadas = useMemo(() => (empresas ? ordenarPorNome(empresas) : []), [empresas]);
  const areas = useMemo(() => contarAreas(ordenadas), [ordenadas]);
  const totalComVagas = useMemo(() => ordenadas.filter((e) => e.links.vagas).length, [ordenadas]);
  const filtradas = useMemo(
    () => filtrarEmpresas(ordenadas, { busca: buscaAdiada, area, comVagas }),
    [ordenadas, buscaAdiada, area, comVagas],
  );

  const atualizar = (mudanca: Partial<Filtros>) => {
    setParametros(urlDosFiltros({ ...filtros, busca, ...mudanca }), { replace: true });
  };

  const limpar = () => {
    setBusca('');
    setParametros(new URLSearchParams(), { replace: true });
  };

  const temFiltro = Boolean(busca.trim() || area || comVagas);

  return (
    <section className="conteudo pagina pagina--larga">
      <p className="sobretitulo">Conhecer</p>
      <h1 className="pagina__titulo">Empresas</h1>
      <p className="pagina__texto">
        As empresas do ecossistema de tecnologia do Recife, a partir do diretório público do Porto Digital e da curadoria da
        MangueStack. Cada página mostra de onde veio cada informação.
      </p>

      <form className="filtros" role="search" onSubmit={(evento) => evento.preventDefault()}>
        <div className="filtros__campo filtros__campo--busca">
          <label htmlFor="busca">Buscar</label>
          <input
            id="busca"
            type="search"
            value={busca}
            placeholder="Nome, área ou o que a empresa faz"
            autoComplete="off"
            onChange={(evento) => {
              setBusca(evento.target.value);
              atualizar({ busca: evento.target.value });
            }}
          />
        </div>
        <div className="filtros__campo">
          <label htmlFor="area">Área</label>
          <select id="area" value={area} onChange={(evento) => atualizar({ area: evento.target.value })}>
            <option value="">Todas as áreas</option>
            {areas.map(({ area: nome, total }) => (
              <option key={nome} value={nome}>
                {nome} ({total})
              </option>
            ))}
          </select>
        </div>
        <label className="filtros__opcao">
          <input
            type="checkbox"
            checked={comVagas}
            onChange={(evento) => atualizar({ comVagas: evento.target.checked })}
          />
          Com página de vagas ({totalComVagas})
        </label>
      </form>

      {carregando && <ListaCarregando />}

      {erro && (
        <p className="aviso-erro" role="alert">
          Não foi possível carregar as empresas agora. Tente de novo em alguns minutos.
        </p>
      )}

      {empresas && (
        <>
          <div className="resultados">
            <p className="resultados__resumo" aria-live="polite">
              {resumoDosResultados(ordenadas.length, filtradas.length)}
            </p>
            {temFiltro && (
              <button type="button" className="botao-texto" onClick={limpar}>
                Limpar filtros
              </button>
            )}
          </div>
          {filtradas.length > 0 ? (
            <ul className="grade-empresas">
              {filtradas.map((empresa) => (
                <li key={empresa.id}>
                  <CartaoEmpresa empresa={empresa} />
                </li>
              ))}
            </ul>
          ) : (
            <div className="vazio">
              <p>Nenhuma empresa corresponde a esses filtros.</p>
              <button type="button" className="botao botao--secundario" onClick={limpar}>
                Ver todas as empresas
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
