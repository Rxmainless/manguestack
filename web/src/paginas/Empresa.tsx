import type { ReactNode } from 'react';
import { Link, useParams } from 'react-router';
import { LogoEmpresa } from '../componentes/empresas/LogoEmpresa';
import { SuaEmpresa } from '../componentes/empresas/SuaEmpresa';
import { Esqueleto } from '../componentes/Esqueleto';
import { useEmpresas } from '../hooks/useEmpresas';
import { linkDePedido } from '../lib/pedidos';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';
import {
  dataBrasileira,
  pendenciasExplicadas,
  siteSemConexaoSegura,
  verificadaAtiva,
  linksDaPropriaEmpresa,
  type Empresa as DadosEmpresa,
} from '../lib/empresas';
import '../styles/empresas.css';

const ROTULOS_DOS_CAMPOS: Record<string, string> = {
  nome: 'Nome',
  logo: 'Logo',
  descricao: 'Descrição',
  areas: 'Áreas',
  tipo: 'Tipo',
  links: 'Site, LinkedIn e vagas',
  links_automaticos: 'Links encontrados no site oficial',
  atividade: 'O que faz',
  bairro: 'Bairro',
  abertura: 'Ano de abertura',
  site: 'Site',
  tecnologias: 'Tecnologias',
  verificacao: 'Verificação cadastral',
};

function LinkExterno({ href, children, destaque = false }: { href: string; children: ReactNode; destaque?: boolean }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={destaque ? 'botao botao--primario' : 'botao botao--secundario'}
    >
      {children}
      <span className="visualmente-oculto"> (abre em nova aba)</span>
    </a>
  );
}

function Voltar() {
  return (
    <Link to="/empresas" className="voltar">
      ← Todas as empresas
    </Link>
  );
}

function Detalhes({ empresa }: { empresa: DadosEmpresa }) {
  const { links, verificacao } = empresa;
  const fontes = Object.entries(empresa.fontes);
  const pendencias = pendenciasExplicadas(empresa);
  const temLinks = Boolean(links.vagas || links.site || links.linkedin || empresa.perfilOficial);

  return (
    <article className="empresa">
      <header className="empresa__cabeca">
        <LogoEmpresa nome={empresa.nome} logo={empresa.logo} tamanho="grande" />
        <div>
          <h1 className="pagina__titulo">{empresa.nome}</h1>
          <p className="empresa__areas">
            {[empresa.areaPrincipal, empresa.areaSecundaria].filter(Boolean).join(' · ')}
            <span className="etiqueta">{empresa.origem === 'registro' ? 'Registro oficial' : empresa.tipo}</span>
          </p>
        </div>
      </header>

      {empresa.descricao && <p className="empresa__descricao">{empresa.descricao}</p>}

      {empresa.origem === 'registro' && (
        <dl className="empresa__registro">
          {empresa.atividade && (
            <div>
              <dt>O que faz</dt>
              <dd>{empresa.atividade}</dd>
            </div>
          )}
          {empresa.bairro && (
            <div>
              <dt>Bairro</dt>
              <dd>{empresa.bairro}</dd>
            </div>
          )}
          {empresa.abertura && (
            <div>
              <dt>Desde</dt>
              <dd>{empresa.abertura}</dd>
            </div>
          )}
        </dl>
      )}

      {temLinks ? (
        <div className="empresa__acoes">
          {links.vagas && (
            <LinkExterno href={links.vagas} destaque>
              Ver vagas
            </LinkExterno>
          )}
          {links.site && (
            <LinkExterno href={links.site}>
              Site oficial{siteSemConexaoSegura(empresa) && ' (sem conexão segura)'}
            </LinkExterno>
          )}
          {links.linkedin && <LinkExterno href={links.linkedin}>LinkedIn da empresa</LinkExterno>}
          {empresa.perfilOficial && <LinkExterno href={empresa.perfilOficial}>Perfil no Porto Digital</LinkExterno>}
        </div>
      ) : empresa.origem === 'registro' ? (
        <div className="empresa__convite">
          <p>
            <strong>Esta é a sua empresa?</strong> Envie o site oficial e ela passa a aparecer com LinkedIn e página de vagas.
          </p>
          <LinkExterno href={linkDePedido({ tipo: 'Correção de dados', empresa: empresa.nome, perfil: window.location.href })}>
            Enviar o site oficial
          </LinkExterno>
        </div>
      ) : (
        <p className="empresa__sem-links">Os links oficiais desta empresa ainda não passaram pela curadoria.</p>
      )}

      {temLinks && linksDaPropriaEmpresa(empresa) && (
        <p className="empresa__credito">
          Links publicados pela própria {empresa.nome} no site oficial e conferidos pela MangueStack.
        </p>
      )}

      {empresa.tecnologias.length > 0 && (
        <section className="empresa__bloco" aria-labelledby="tecnologias-titulo">
          <h2 id="tecnologias-titulo" className="empresa__subtitulo">Tecnologias e metodologias</h2>
          <ul className="empresa__tecnologias">
            {empresa.tecnologias.map((nome) => (
              <li key={nome}>
                <Link to={`/empresas?tecnologia=${encodeURIComponent(nome)}`} className="etiqueta etiqueta--tecnologia">
                  {nome}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {verificacao && (
        <section className="empresa__bloco" aria-labelledby="verificacao-titulo">
          <h2 id="verificacao-titulo" className="empresa__subtitulo">
            {verificadaAtiva(empresa) ? 'Empresa verificada' : 'Situação cadastral'}
          </h2>
          <p>
            Em {dataBrasileira(verificacao.data)}, o CNPJ constava como <strong>{verificacao.situacao.toLowerCase()}</strong> na
            Receita Federal, com sede em {verificacao.municipio}/{verificacao.uf}.
            {verificacao.cadastroMunicipal && ' Também aparece no cadastro de empresas de tecnologia da Prefeitura do Recife.'}
          </p>
        </section>
      )}

      {pendencias.length > 0 && (
        <section className="empresa__bloco empresa__pendencias" aria-labelledby="pendencias-titulo">
          <h2 id="pendencias-titulo" className="empresa__subtitulo">O que ainda falta</h2>
          <ul>
            {pendencias.map(({ rotulo, texto }) => (
              <li key={rotulo}>
                <strong>{rotulo}.</strong> {texto}
              </li>
            ))}
          </ul>
        </section>
      )}

      <SuaEmpresa empresa={empresa} />

      <p className="empresa__pedido">
        Algo errado nesta página?{' '}
        <a
          href={linkDePedido({ tipo: 'Correção de dados', empresa: empresa.nome, perfil: window.location.href })}
          target="_blank"
          rel="noopener noreferrer"
        >
          Pedir correção ou remoção
          <span className="visualmente-oculto"> (abre em nova aba)</span>
        </a>{' '}
        · <Link to="/dados">Como usamos os dados</Link>
      </p>

      {fontes.length > 0 && (
        <section className="empresa__bloco" aria-labelledby="fontes-titulo">
          <h2 id="fontes-titulo" className="empresa__subtitulo">De onde vêm estes dados</h2>
          <dl className="empresa__fontes">
            {fontes.map(([campo, origem]) => (
              <div key={campo}>
                <dt>{ROTULOS_DOS_CAMPOS[campo] ?? campo}</dt>
                <dd>
                  {origem.fonte}, {dataBrasileira(origem.data)}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </article>
  );
}

export function Empresa() {
  const { id } = useParams();
  const { empresas, carregando, erro } = useEmpresas();
  const empresa = empresas?.find((e) => e.id === id) ?? null;
  useTituloDaPagina(empresa?.nome ?? (carregando ? null : 'Empresa não encontrada'));

  return (
    <section className="conteudo pagina pagina--larga">
      <Voltar />
      {carregando && (
        <div className="empresa" aria-busy="true">
          <Esqueleto altura="72px" largura="72px" />
          <Esqueleto altura="2.4rem" largura="60%" />
          <Esqueleto altura="1rem" largura="90%" />
        </div>
      )}
      {erro && (
        <p className="aviso-erro" role="alert">
          Não foi possível carregar os dados desta empresa agora. Tente de novo em alguns minutos.
        </p>
      )}
      {empresas && !empresa && (
        <div className="vazio">
          <h1 className="pagina__titulo">Empresa não encontrada</h1>
          <p className="pagina__texto">Ela pode ter saído do diretório ou o endereço pode estar incompleto.</p>
        </div>
      )}
      {empresa && <Detalhes empresa={empresa} />}
    </section>
  );
}
