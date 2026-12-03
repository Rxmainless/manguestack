import { useMemo, type ReactNode } from 'react';
import { Link, useSearchParams } from 'react-router';
import { Esqueleto } from '../componentes/Esqueleto';
import { useFetchJSON } from '../hooks/useFetchJSON';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';
import {
  URL_NOVIDADES_DADOS,
  URL_NOVIDADES_SITE,
  agruparPorMes,
  diaCurto,
  diaDaSemana,
  filtroDaUrl,
  lerNovidadesDoSite,
  lerSemanas,
  linhaDoTempo,
  nomeDoMes,
  plural,
  type Citacao,
  type FiltroDeNovidade,
  type Novidade,
  type SemanaDeDados,
} from '../lib/novidades';
import '../styles/novidades.css';

const NOMES_POR_GRUPO = 10;

const FILTROS: { valor: FiltroDeNovidade; rotulo: string }[] = [
  { valor: '', rotulo: 'Tudo' },
  { valor: 'site', rotulo: 'Site' },
  { valor: 'dados', rotulo: 'Dados' },
];

function ListaDeEmpresas({ lista }: { lista: Citacao[] }) {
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
      {resto > 0 || !visiveis.at(-1)?.nome.endsWith('.') ? '.' : ''}
    </>
  );
}

function Boletim({ semana }: { semana: SemanaDeDados }) {
  const numeros: { valor: number; rotulo: string; destino?: string }[] = [
    { valor: semana.registradas, rotulo: semana.registradas === 1 ? 'empresa registrada nova' : 'empresas registradas novas', destino: '/empresas?origem=registro' },
    { valor: semana.chegaram.length, rotulo: semana.chegaram.length === 1 ? 'chegou pelo Porto Digital' : 'chegaram pelo Porto Digital' },
    { valor: semana.vagas.length, rotulo: semana.vagas.length === 1 ? 'página de vagas nova' : 'páginas de vagas novas', destino: '/empresas?vagas=1' },
    { valor: semana.linkedin.length, rotulo: semana.linkedin.length === 1 ? 'LinkedIn novo' : 'LinkedIns novos' },
    { valor: semana.verificadas.length, rotulo: semana.verificadas.length === 1 ? 'selo de verificada' : 'selos de verificada' },
  ].filter((n) => n.valor > 0);

  const nomes: { rotulo: string; lista: Citacao[] }[] = [
    { rotulo: 'Chegaram pelo Porto Digital', lista: semana.chegaram },
    { rotulo: 'Páginas de vagas novas', lista: semana.vagas },
    { rotulo: 'Agora com LinkedIn', lista: semana.linkedin },
    { rotulo: 'Ganharam o selo de verificada', lista: semana.verificadas },
  ].filter((grupo) => grupo.lista.length > 0);

  const saidas = [
    semana.sairamEmpresas > 0 && plural(semana.sairamEmpresas, 'empresa saiu do diretório', 'empresas saíram do diretório'),
    semana.sairamLinks > 0 && plural(semana.sairamLinks, 'link saiu por não funcionar mais', 'links saíram por não funcionarem mais'),
  ].filter(Boolean);

  return (
    <div className="boletim">
      <h3 className="boletim__titulo">Os dados desta semana</h3>
      {numeros.length > 0 && (
        <dl className="boletim__numeros">
          {numeros.map(({ valor, rotulo, destino }) => (
            <div key={rotulo} className="boletim__numero">
              <dt>{destino ? <Link to={destino}>{rotulo}</Link> : rotulo}</dt>
              <dd>{valor.toLocaleString('pt-BR')}</dd>
            </div>
          ))}
        </dl>
      )}
      {nomes.map(({ rotulo, lista }) => (
        <p key={rotulo} className="boletim__nomes">
          <span className="boletim__rotulo">{rotulo}:</span> <ListaDeEmpresas lista={lista} />
        </p>
      ))}
      {saidas.length > 0 && <p className="boletim__saidas">Também nesta semana: {saidas.join('; ')}.</p>}
    </div>
  );
}

function Item({ novidade }: { novidade: Novidade }): ReactNode {
  if (novidade.tipo === 'dados') return <Boletim semana={novidade} />;
  return <p className="novidade__frase">{novidade.texto}</p>;
}

export function Novidades() {
  useTituloDaPagina('O que há de novo');
  const [parametros, setParametros] = useSearchParams();
  const filtro = filtroDaUrl(parametros.get('tipo'));
  const dados = useFetchJSON<unknown>(URL_NOVIDADES_DADOS);
  const site = useFetchJSON<unknown>(URL_NOVIDADES_SITE);
  const carregando = dados.carregando || site.carregando;
  const linha = useMemo(
    () => linhaDoTempo(lerNovidadesDoSite(site.dados), lerSemanas(dados.dados)),
    [site.dados, dados.dados],
  );
  const meses = useMemo(() => agruparPorMes(linha, filtro), [linha, filtro]);
  const ultima = linha[0]?.data;

  const escolher = (valor: FiltroDeNovidade) =>
    setParametros(valor ? { tipo: valor } : {}, { replace: true, preventScrollReset: true });

  return (
    <article className="conteudo pagina novidades">
      <header className="novidades__cabeca">
        <p className="sobretitulo">Novidades</p>
        <h1 className="pagina__titulo">O que há de novo</h1>
        <p className="pagina__texto">
          O que mudou no site e nos dados da MangueStack. Os dados são atualizados sozinhos toda segunda; quando algo muda,
          aparece aqui. <Link to="/dados">Como usamos os dados</Link>
        </p>
        {ultima && (
          <p className="novidades__atualizado">
            Última mudança em <time dateTime={ultima}>{diaCurto(ultima)}</time>
          </p>
        )}
      </header>

      <nav className="novidades__filtros" aria-label="Mostrar">
        {FILTROS.map(({ valor, rotulo }) => (
          <button key={rotulo} type="button" aria-pressed={filtro === valor} onClick={() => escolher(valor)}>
            {rotulo}
          </button>
        ))}
      </nav>

      {carregando && (
        <div className="novidades__carregando" aria-busy="true" aria-label="Carregando novidades">
          <Esqueleto altura="1.6rem" largura="40%" />
          <Esqueleto altura="1.2rem" largura="80%" />
          <Esqueleto altura="1.2rem" largura="70%" />
        </div>
      )}

      {!carregando && meses.length === 0 && (
        <p className="novidades__vazio">
          {filtro === 'dados'
            ? 'Os dados ainda não mudaram desde que esta página foi criada. A primeira semana aparece depois da próxima atualização de segunda.'
            : 'Ainda não há novidades por aqui.'}
        </p>
      )}

      {meses.map(({ mes, dias }) => (
        <section key={mes} className="novidades__mes" aria-labelledby={`mes-${mes}`}>
          <h2 id={`mes-${mes}`}>{nomeDoMes(mes)}</h2>
          {dias.map(({ data, itens }) => {
            const tipos = [...new Set(itens.map((i) => i.tipo))];
            return (
              <div key={data} className="novidades__dia">
                <div className="novidades__quando">
                  <time dateTime={data} className="novidades__data">
                    {diaCurto(data)}
                  </time>
                  <span className="novidades__semana">{diaDaSemana(data)}</span>
                  <span className="novidades__tipos">
                    {tipos.map((tipo) => (
                      <span key={tipo} className={`novidades__tipo novidades__tipo--${tipo}`}>
                        {tipo === 'site' ? 'Site' : 'Dados'}
                      </span>
                    ))}
                  </span>
                </div>
                <div className="novidades__itens">
                  {itens.map((novidade, indice) => (
                    <Item key={`${novidade.tipo}-${indice}`} novidade={novidade} />
                  ))}
                </div>
              </div>
            );
          })}
        </section>
      ))}
    </article>
  );
}
