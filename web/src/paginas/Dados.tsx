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
          <li>Cadastro de empresas da Prefeitura do Recife, para indicar as empresas registradas</li>
          <li>BrasilAPI, com dados da Receita Federal, para conferir o cadastro pelo CNPJ</li>
        </ul>
        <p>
          A coleta roda toda semana. Cada perfil de empresa mostra a fonte e a data de cada informação. Os dados que vêm da
          Prefeitura, tanto os números agregados quanto o bairro e o ano das empresas registradas, seguem a licença ODbL e são
          publicados com a mesma licença.
        </p>
      </section>

      <section aria-labelledby="dados-curadoria">
        <h2 id="dados-curadoria">Como funciona a curadoria</h2>
        <p>
          O diretório do Porto Digital não traz LinkedIn nem página de vagas. Toda semana, a curadoria automática lê o site
          oficial de cada empresa e só aprova um link quando ele cita o nome da própria empresa; na dúvida, o link fica de fora
          e é procurado de novo na semana seguinte. Links que deixam de funcionar saem do site sozinhos. Correções feitas por
          pessoas sempre têm prioridade sobre o que a máquina encontrou.
        </p>
        <p>
          Quando faltam dados, o perfil diz o que falta e por quê, na seção “O que ainda falta”. Uma empresa sem CNPJ publicado
          continua listada, com o aviso de cadastro não verificado.
        </p>
      </section>

      <section aria-labelledby="dados-registradas">
        <h2 id="dados-registradas">Empresas registradas</h2>
        <p>
          Além das empresas do Porto Digital, o diretório mostra empresas de tecnologia com registro oficial no Recife. O
          cadastro da Prefeitura indica as candidatas e cada uma é conferida na Receita Federal. Só entram empresas ativas, com
          sede no Recife, com atividade principal de tecnologia na Receita, com um nome que não é nome de pessoa e com dois
          ou mais sócios ou porte acima de microempresa.
        </p>
        <p>
          Ficam de fora MEIs, empresários individuais e empresas de uma pessoa só, para não expor profissionais como se fossem
          empresas. Os sócios são contados e descartados na hora, e o CNPJ não aparece no site. Uma empresa pode pedir para
          sair a qualquer momento, e uma empresa de uma pessoa só pode pedir para entrar.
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
