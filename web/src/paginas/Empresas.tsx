import { useDeferredValue, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router';
import { CartaoEmpresa } from '../componentes/empresas/CartaoEmpresa';
import { TabelaEmpresas } from '../componentes/empresas/TabelaEmpresas';
import { Esqueleto } from '../componentes/Esqueleto';
import { useEmpresas } from '../hooks/useEmpresas';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';
import {
  contarAreas,
  contarTecnologias,
  filtrarEmpresas,
  filtrosDaUrl,
  ordenacaoDaUrl,
  ordenarEmpresas,
  temDadosParciais,
  type Completude,
  type FiltroDeOrigem,
  contarRegistradas,
  type Ordenacao,
  type Visao,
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
  const { area, tecnologia, comVagas } = filtros;
  const completude = filtros.completude ?? '';
  const origem = filtros.origem ?? '';
  const { ordenacao, direcao, visao } = ordenacaoDaUrl(parametros);
  const [busca, setBusca] = useState(filtros.busca);
  const [filtrosAbertos, setFiltrosAbertos] = useState(false);
  const buscaAdiada = useDeferredValue(busca);

  const ordenadas = useMemo(
    () => (empresas ? ordenarEmpresas(empresas, ordenacao, direcao) : []),
    [empresas, ordenacao, direcao],
  );
  const areas = useMemo(() => contarAreas(ordenadas), [ordenadas]);
  const tecnologias = useMemo(() => contarTecnologias(ordenadas), [ordenadas]);
  const totalComVagas = useMemo(() => ordenadas.filter((e) => e.links.vagas).length, [ordenadas]);
  const totalParciais = useMemo(() => ordenadas.filter(temDadosParciais).length, [ordenadas]);
  const totalRegistradas = useMemo(() => contarRegistradas(ordenadas), [ordenadas]);
  const filtradas = useMemo(
    () => filtrarEmpresas(ordenadas, { busca: buscaAdiada, area, tecnologia, comVagas, completude, origem }),
    [ordenadas, buscaAdiada, area, tecnologia, comVagas, completude, origem],
  );

  const atualizar = (mudancas: Record<string, string | null>) => {
    setParametros(
      (atuais) => {
        const novos = new URLSearchParams(atuais);
        for (const [chave, valor] of Object.entries(mudancas)) {
          if (valor) novos.set(chave, valor);
          else novos.delete(chave);
        }
        return novos;
      },
      { replace: true },
    );
  };

  const ordenar = (coluna: Ordenacao) => {
    const inverter = coluna === ordenacao && direcao === 'asc';
    atualizar({ ordem: coluna === 'nome' ? null : coluna, direcao: inverter ? 'desc' : null });
  };

  const trocarVisao = (nova: Visao) => atualizar({ visao: nova === 'cartoes' ? null : nova });

  const limpar = () => {
    setBusca('');
    atualizar({ busca: null, area: null, tecnologia: null, vagas: null, completude: null, origem: null });
  };

  const temFiltro = Boolean(busca.trim() || area || tecnologia || comVagas || completude || origem);
  const filtrosAtivos = [area, tecnologia, completude, comVagas, origem].filter(Boolean).length;

  return (
    <section className="conteudo pagina pagina--larga">
      <p className="sobretitulo">Conhecer</p>
      <h1 className="pagina__titulo">Empresas</h1>
      <p className="pagina__texto">
        As empresas do ecossistema de tecnologia do Recife: as do diretório público do Porto Digital e as empresas de
        tecnologia com registro oficial na cidade, conferidas na Receita Federal. Cada página mostra de onde veio cada
        informação.
      </p>

      <form
        className={filtrosAbertos ? 'filtros filtros--abertos' : 'filtros'}
        role="search"
        onSubmit={(evento) => evento.preventDefault()}
      >
        <div className="filtros__campo filtros__campo--busca">
          <label htmlFor="busca">Buscar</label>
          <input
            id="busca"
            type="search"
            value={busca}
            placeholder="Nome, área, tecnologia ou o que a empresa faz"
            autoComplete="off"
            onChange={(evento) => {
              setBusca(evento.target.value);
              atualizar({ busca: evento.target.value.trim() ? evento.target.value : null });
            }}
          />
        </div>
        <button
          type="button"
          className="filtros__alternar"
          aria-expanded={filtrosAbertos}
          aria-controls="filtros-extras"
          onClick={() => setFiltrosAbertos((aberto) => !aberto)}
        >
          {filtrosAbertos ? 'Esconder filtros' : 'Filtrar'}
          {filtrosAtivos > 0 && ` (${filtrosAtivos})`}
        </button>
        <div id="filtros-extras" className="filtros__extras">
          <div className="filtros__campo">
            <label htmlFor="area">Área</label>
            <select id="area" value={area} onChange={(evento) => atualizar({ area: evento.target.value || null })}>
              <option value="">Todas</option>
              {areas.map(({ area: nome, total }) => (
                <option key={nome} value={nome}>
                  {nome} ({total})
                </option>
              ))}
            </select>
          </div>
          <div className="filtros__campo">
            <label htmlFor="tecnologia">Tecnologia</label>
            <select
              id="tecnologia"
              value={tecnologia}
              disabled={tecnologias.length === 0}
              onChange={(evento) => atualizar({ tecnologia: evento.target.value || null })}
            >
              <option value="">Todas</option>
              {tecnologias.map(({ tecnologia: nome, total }) => (
                <option key={nome} value={nome}>
                  {nome} ({total})
                </option>
              ))}
            </select>
          </div>
          <div className="filtros__campo">
            <label htmlFor="origem">Origem</label>
            <select
              id="origem"
              value={origem}
              onChange={(evento) => atualizar({ origem: (evento.target.value as FiltroDeOrigem) || null })}
            >
              <option value="">Todas</option>
              <option value="porto-digital">Porto Digital ({ordenadas.length - totalRegistradas})</option>
              <option value="registro">Registro oficial ({totalRegistradas})</option>
            </select>
          </div>
          <div className="filtros__campo">
            <label htmlFor="completude">Completude</label>
            <select
              id="completude"
              value={completude}
              onChange={(evento) => atualizar({ completude: (evento.target.value as Completude) || null })}
            >
              <option value="">Todas</option>
              <option value="completas">Dados completos ({ordenadas.length - totalParciais})</option>
              <option value="parciais">Dados parciais ({totalParciais})</option>
            </select>
          </div>
          <label className="filtros__opcao">
            <input
              type="checkbox"
              checked={comVagas}
              onChange={(evento) => atualizar({ vagas: evento.target.checked ? '1' : null })}
            />
            Com página de vagas ({totalComVagas})
          </label>
        </div>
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
            <div className="resultados__acoes">
              {temFiltro && (
                <button type="button" className="botao-texto" onClick={limpar}>
                  Limpar filtros
                </button>
              )}
              <div className="alternar-visao" role="group" aria-label="Forma de exibição">
                <button type="button" aria-pressed={visao === 'cartoes'} onClick={() => trocarVisao('cartoes')}>
                  Cards
                </button>
                <button type="button" aria-pressed={visao === 'tabela'} onClick={() => trocarVisao('tabela')}>
                  Tabela
                </button>
              </div>
            </div>
          </div>
          {filtradas.length > 0 && visao === 'tabela' && (
            <TabelaEmpresas empresas={filtradas} ordenacao={ordenacao} direcao={direcao} aoOrdenar={ordenar} />
          )}
          {filtradas.length > 0 && visao === 'cartoes' && (
            <ul className="grade-empresas">
              {filtradas.map((empresa) => (
                <li key={empresa.id}>
                  <CartaoEmpresa empresa={empresa} />
                </li>
              ))}
            </ul>
          )}
          {filtradas.length === 0 && (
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
