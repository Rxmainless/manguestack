import { Link } from 'react-router';

interface Caminho {
  verbo: string;
  texto: string;
  cor: 'verde' | 'azul' | 'terra' | 'ocre';
  link?: { para: string; rotulo: string };
}

const CAMINHOS: readonly Caminho[] = [
  {
    verbo: 'Conhecer',
    texto: 'Um diretório com o que cada empresa faz, sua área e onde fica.',
    cor: 'verde',
    link: { para: '/empresas', rotulo: 'Explorar o diretório' },
  },
  {
    verbo: 'Aprender',
    texto: 'O painel do mercado: como o setor cresce, quais áreas estão em alta e onde as empresas se concentram.',
    cor: 'azul',
  },
  {
    verbo: 'Descobrir',
    texto: 'Quem está contratando agora, com link direto para a vaga na página da empresa.',
    cor: 'terra',
  },
  {
    verbo: 'Conectar',
    texto: 'Site oficial e LinkedIn de cada empresa, para falar direto com quem contrata.',
    cor: 'ocre',
    link: { para: '/empresas', rotulo: 'Encontrar empresas' },
  },
];

export function Caminhos() {
  return (
    <section id="caminhos" className="caminhos" aria-labelledby="caminhos-titulo">
      <div className="conteudo">
        <h2 id="caminhos-titulo" className="caminhos__titulo">Quatro caminhos, um só lugar</h2>
        <div className="caminhos__pilha">
          {CAMINHOS.map((caminho) => (
            <article key={caminho.verbo} className={`caminho caminho--${caminho.cor}`}>
              <h3 className="caminho__verbo">{caminho.verbo}</h3>
              <div>
                <p>{caminho.texto}</p>
                {caminho.link ? (
                  <Link to={caminho.link.para} className="caminho__link">{caminho.link.rotulo}</Link>
                ) : (
                  <span className="caminho__breve">Em breve</span>
                )}
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
