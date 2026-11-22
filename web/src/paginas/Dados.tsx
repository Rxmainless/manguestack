import { Link } from 'react-router';
import { useTituloDaPagina } from '../hooks/useTituloDaPagina';
import { FONTES } from '../lib/fontes';
import { PRAZOS, linkDePedido } from '../lib/pedidos';
import '../styles/dados.css';

const NUNCA_PUBLICAMOS = [
  'CPF, nome de pessoa física ou endereço residencial',
  'Nome, CPF ou participação de sócios',
  'E-mail ou telefone de pessoas',
  'O CNPJ das empresas: ele só é usado para conferir o cadastro na Receita',
  'Empresas registradas como MEI ou empresário individual, mesmo que divulguem o próprio cadastro',
  'Perfis pessoais do LinkedIn: só a página oficial da empresa',
];

export function Dados() {
  useTituloDaPagina('Como usamos os dados');

  return (
    <article className="conteudo pagina dados">
      <p className="sobretitulo">Transparência</p>
      <h1 className="pagina__titulo">Como usamos os dados</h1>
      <p className="pagina__texto">
        A MangueStack reúne informações públicas sobre empresas de tecnologia do Recife. Esta página explica de onde elas vêm, o
        que nunca publicamos e como pedir uma correção ou remoção.
      </p>

      <section aria-labelledby="dados-fontes">
        <h2 id="dados-fontes">De onde vêm os dados</h2>
        <ul className="dados__lista">
          {FONTES.map((fonte) => (
            <li key={fonte.url}>
              <a href={fonte.url} target="_blank" rel="noreferrer">{fonte.nome}</a>
              {fonte.licenca && <span> · licença {fonte.licenca}</span>}
            </li>
          ))}
          <li>Curadoria da MangueStack, feita a partir do site oficial de cada empresa</li>
          <li>BrasilAPI, com dados da Receita Federal, para conferir o cadastro pelo CNPJ</li>
        </ul>
        <p>
          A coleta roda toda semana. Cada perfil de empresa mostra a fonte e a data de cada informação. Os números agregados da
          Prefeitura seguem a licença ODbL e são publicados com a mesma licença.
        </p>
      </section>

      <section aria-labelledby="dados-curadoria">
        <h2 id="dados-curadoria">Como funciona a curadoria</h2>
        <p>
          O diretório do Porto Digital não traz LinkedIn nem página de vagas. A curadoria busca esses links no site oficial de cada
          empresa e confere o CNPJ na Receita. Cada lote é revisado por uma pessoa antes de entrar no site.
        </p>
        <p>
          Quando faltam dados, o perfil diz o que falta e por quê, na seção “O que ainda falta”. Uma empresa sem CNPJ publicado
          continua listada, com o aviso de cadastro não verificado.
        </p>
      </section>

      <section aria-labelledby="dados-nunca">
        <h2 id="dados-nunca">O que nunca publicamos</h2>
        <ul className="dados__lista">
          {NUNCA_PUBLICAMOS.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        <p>A coleta é interrompida automaticamente se encontrar algo parecido com um CPF, e-mail ou telefone.</p>
      </section>

      <section aria-labelledby="dados-uso">
        <h2 id="dados-uso">Estatísticas de uso</h2>
        <p>
          Medimos quantas pessoas visitam cada página com o Cloudflare Web Analytics, que não usa cookies e não identifica quem
          visita. Não há cadastro nem login.
        </p>
      </section>

      <section aria-labelledby="dados-pedidos">
        <h2 id="dados-pedidos">Correção, remoção ou inclusão</h2>
        <p>
          Os pedidos são feitos num formulário público no GitHub, que exige uma conta gratuita. Tudo o que for escrito lá fica
          público, então não inclua dados pessoais.
        </p>
        <dl className="dados__prazos">
          {PRAZOS.map(({ pedido, prazo }) => (
            <div key={pedido}>
              <dt>{pedido}</dt>
              <dd>{prazo}</dd>
            </div>
          ))}
        </dl>
        <a href={linkDePedido()} target="_blank" rel="noopener noreferrer" className="botao botao--primario">
          Fazer um pedido
          <span className="visualmente-oculto"> (abre em nova aba)</span>
        </a>
      </section>

      <p className="dados__volta">
        <Link to="/empresas">Ver as empresas</Link>
      </p>
    </article>
  );
}
