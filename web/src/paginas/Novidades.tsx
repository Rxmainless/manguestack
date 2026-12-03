import { useMemo, type ReactNode } from 'react';
import { Link } from 'react-router';
import { Esqueleto } from '../componentes/Esqueleto';
import { useFetchJSON } from '../hooks/useFetchJSON';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';
import { dataBrasileira } from '../lib/empresas';
import {
  URL_NOVIDADES_DADOS,
  URL_NOVIDADES_SITE,
  lerNovidadesDoSite,
  lerSemanas,
  linhaDoTempo,
  plural,
  type Citacao,
  type SemanaDeDados,
} from '../lib/novidades';
import '../styles/novidades.css';

const NOMES_POR_GRUPO = 8;

function Empresas({ lista }: { lista: Citacao[] }) {
  const visiveis = lista.slice(0, NOMES_POR_GRUPO);
  const resto = lista.length - visiveis.length;
  return (
    <>
      {visiveis.map((empresa, indice) => (
        <span key={empresa.id}>
          {indice > 0 && (indice === visiveis.length - 1 && resto === 0 ? ' e ' : ', ')}
          <Link to={`/empresas/${encodeURIComponent(empresa.id)}`}>{empresa.nome}</Link>
        </span>
      ))}
      {resto > 0 && ` e mais ${resto.toLocaleString('pt-BR')}`}
    </>
  );
}

function Semana({ semana }: { semana: SemanaDeDados }) {
  const itens: { chave: string; conteudo: ReactNode }[] = [];
  if (semana.chegaram.length > 0) {
    itens.push({
      chave: 'chegaram',
      conteudo: (
        <>
          <strong>Chegaram ao diretório do Porto Digital:</strong> <Empresas lista={semana.chegaram} />
        </>
      ),
    });
  }
  if (semana.registradas > 0) {
    itens.push({
      chave: 'registradas',
      conteudo: (
        <>
          <strong>Empresas registradas novas:</strong>{' '}
          <Link to="/empresas?origem=registro">
            {plural(semana.registradas, 'empresa de tecnologia', 'empresas de tecnologia')} com registro oficial no Recife
          </Link>
        </>
      ),
    });
  }
  if (semana.verificadas.length > 0) {
    itens.push({
      chave: 'verificadas',
      conteudo: (
        <>
          <strong>Ganharam o selo de verificada:</strong> <Empresas lista={semana.verificadas} />
        </>
      ),
    });
  }
  if (semana.vagas.length > 0) {
    itens.push({
      chave: 'vagas',
      conteudo: (
        <>
          <strong>Novas páginas de vagas:</strong> <Empresas lista={semana.vagas} />
        </>
      ),
    });
  }
  if (semana.linkedin.length > 0) {
    itens.push({
      chave: 'linkedin',
      conteudo: (
        <>
          <strong>Agora com LinkedIn:</strong> <Empresas lista={semana.linkedin} />
        </>
      ),
    });
  }
  const saidas = [
    semana.sairamEmpresas > 0 && plural(semana.sairamEmpresas, 'empresa saiu do diretório', 'empresas saíram do diretório'),
    semana.sairamLinks > 0 && plural(semana.sairamLinks, 'link saiu por não funcionar mais', 'links saíram por não funcionarem mais'),
  ].filter(Boolean);
  if (saidas.length > 0) {
    itens.push({ chave: 'saidas', conteudo: <span className="novidade__saidas">{saidas.join(' · ')}</span> });
  }
  return (
    <ul className="novidade__itens">
      {itens.map(({ chave, conteudo }) => (
        <li key={chave}>{conteudo}</li>
      ))}
    </ul>
  );
}

export function Novidades() {
  useTituloDaPagina('O que há de novo');
  const dados = useFetchJSON<unknown>(URL_NOVIDADES_DADOS);
  const site = useFetchJSON<unknown>(URL_NOVIDADES_SITE);
  const carregando = dados.carregando || site.carregando;
  const linha = useMemo(
    () => linhaDoTempo(lerNovidadesDoSite(site.dados), lerSemanas(dados.dados)),
    [site.dados, dados.dados],
  );

  return (
    <article className="conteudo pagina novidades">
      <p className="sobretitulo">Novidades</p>
      <h1 className="pagina__titulo">O que há de novo</h1>
      <p className="pagina__texto">
        O que mudou no site e nos dados, semana a semana. As atualizações dos dados são feitas automaticamente toda segunda;
        <Link to="/dados"> veja como usamos os dados</Link>.
      </p>

      {carregando && (
        <div className="novidades__lista" aria-busy="true" aria-label="Carregando novidades">
          <Esqueleto altura="5rem" />
          <Esqueleto altura="5rem" />
        </div>
      )}

      {!carregando && linha.length === 0 && (
        <p className="novidades__vazio">Ainda não há novidades registradas. Volte depois da próxima atualização.</p>
      )}

      {!carregando && linha.length > 0 && (
        <ol className="novidades__lista">
          {linha.map((novidade, indice) => (
            <li key={`${novidade.tipo}-${novidade.data}-${indice}`} className={`novidade novidade--${novidade.tipo}`}>
              <p className="novidade__cabeca">
                <time dateTime={novidade.data}>{dataBrasileira(novidade.data)}</time>
                <span className="etiqueta">{novidade.tipo === 'site' ? 'Site' : 'Dados'}</span>
              </p>
              {novidade.tipo === 'site' ? <p className="novidade__texto">{novidade.texto}</p> : <Semana semana={novidade} />}
            </li>
          ))}
        </ol>
      )}
    </article>
  );
}
