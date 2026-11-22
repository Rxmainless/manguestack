import { Link } from 'react-router';
import { temDadosParciais, verificadaAtiva, type Direcao, type Empresa, type Ordenacao } from '../../lib/empresas';
import { LogoEmpresa } from './LogoEmpresa';

interface Props {
  empresas: readonly Empresa[];
  ordenacao: Ordenacao;
  direcao: Direcao;
  aoOrdenar: (ordenacao: Ordenacao) => void;
}

const COLUNAS: readonly { chave: Ordenacao; rotulo: string }[] = [
  { chave: 'nome', rotulo: 'Empresa' },
  { chave: 'area', rotulo: 'Ramos de atuação' },
  { chave: 'tipo', rotulo: 'Tipo' },
];

export function TabelaEmpresas({ empresas, ordenacao, direcao, aoOrdenar }: Props) {
  return (
    <div className="tabela-empresas__rolagem">
      <table className="tabela-empresas">
        <caption className="visualmente-oculto">Empresas do ecossistema, com ramos de atuação e tipo</caption>
        <thead>
          <tr>
            {COLUNAS.map(({ chave, rotulo }) => {
              const ativa = ordenacao === chave;
              return (
                <th key={chave} scope="col" aria-sort={ativa ? (direcao === 'asc' ? 'ascending' : 'descending') : 'none'}>
                  <button type="button" className="tabela-empresas__ordenar" onClick={() => aoOrdenar(chave)}>
                    {rotulo}
                    <span aria-hidden="true" className="tabela-empresas__seta">
                      {ativa ? (direcao === 'asc' ? '↑' : '↓') : '↕'}
                    </span>
                  </button>
                </th>
              );
            })}
            <th scope="col">Destaques</th>
          </tr>
        </thead>
        <tbody>
          {empresas.map((empresa) => (
            <tr key={empresa.id} className="tabela-empresas__linha">
              <th scope="row">
                <span className="tabela-empresas__empresa">
                  <LogoEmpresa nome={empresa.nome} logo={empresa.logo} tamanho="pequeno" />
                  <Link to={`/empresas/${encodeURIComponent(empresa.id)}`}>{empresa.nome}</Link>
                </span>
              </th>
              <td>
                <span className="tabela-empresas__ramo">{empresa.areaPrincipal}</span>
                {empresa.areaSecundaria && (
                  <span className="tabela-empresas__ramo tabela-empresas__ramo--secundario">{empresa.areaSecundaria}</span>
                )}
              </td>
              <td>{empresa.tipo}</td>
              <td>
                <span className="tabela-empresas__selos">
                  {empresa.links.vagas && <span className="etiqueta etiqueta--vagas">Vagas</span>}
                  {verificadaAtiva(empresa) && <span className="etiqueta etiqueta--verificada">Verificada</span>}
                  {temDadosParciais(empresa) && <span className="etiqueta etiqueta--parcial">Parcial</span>}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
