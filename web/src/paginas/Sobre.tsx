const PRINCIPIOS = [
  { titulo: 'Empresas, nunca pessoas', texto: 'Nenhum CPF, nome de pessoa física ou endereço residencial. Só se busca o que será exibido.' },
  { titulo: 'Todo dado tem fonte', texto: 'Cada número mostra de onde veio e quando foi atualizado. Estimativa é chamada de estimativa.' },
  { titulo: 'Aberto e gratuito', texto: 'Sem cadastro e sem custo, com código aberto.' },
  { titulo: 'Independente', texto: 'Usa dados públicos e oficiais, mas não fala em nome do Porto Digital nem da Prefeitura.' },
];

export function Sobre() {
  return (
    <section className="conteudo pagina">
      <p className="sobretitulo">A proposta</p>
      <h1 className="pagina__titulo">Um hub do Recife, com compromisso.</h1>
      <p className="pagina__texto">
        A MangueStack reúne as empresas de tecnologia da cidade e os dados abertos sobre elas, para quem está chegando no setor, quem já trabalha nele, recrutadores, estudantes e universidades.
      </p>
      <ul className="principios">
        {PRINCIPIOS.map((p) => (
          <li key={p.titulo}>
            <h2>{p.titulo}</h2>
            <p>{p.texto}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
