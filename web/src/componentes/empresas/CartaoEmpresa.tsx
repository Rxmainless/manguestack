import { Link } from 'react-router';
import { verificadaAtiva, type Empresa } from '../../lib/empresas';
import { LogoEmpresa } from './LogoEmpresa';

const TECNOLOGIAS_NO_CARTAO = 3;

interface Props {
  empresa: Empresa;
}

export function CartaoEmpresa({ empresa }: Props) {
  const areas = [empresa.areaPrincipal, empresa.areaSecundaria].filter(Boolean).join(' · ');

  return (
    <article className="cartao-empresa">
      <div className="cartao-empresa__topo">
        <LogoEmpresa nome={empresa.nome} logo={empresa.logo} />
        <div className="cartao-empresa__identidade">
          <h2 className="cartao-empresa__nome">
            <Link to={`/empresas/${encodeURIComponent(empresa.id)}`} className="cartao-empresa__link">
              {empresa.nome}
            </Link>
          </h2>
          <p className="cartao-empresa__areas">{areas}</p>
        </div>
      </div>
      {empresa.descricao ? (
        <p className="cartao-empresa__descricao">{empresa.descricao}</p>
      ) : (
        empresa.atividade && <p className="cartao-empresa__descricao">{empresa.atividade}</p>
      )}
      {empresa.tecnologias.length > 0 && (
        <p className="cartao-empresa__tecnologias">
          <span className="visualmente-oculto">Tecnologias: </span>
          {empresa.tecnologias.slice(0, TECNOLOGIAS_NO_CARTAO).join(' · ')}
          {empresa.tecnologias.length > TECNOLOGIAS_NO_CARTAO && ` +${empresa.tecnologias.length - TECNOLOGIAS_NO_CARTAO}`}
        </p>
      )}
      <ul className="cartao-empresa__selos" aria-label="Destaques">
        {empresa.origem === 'registro' ? (
          <li className="etiqueta">Registro oficial</li>
        ) : (
          <li className="etiqueta">{empresa.tipo}</li>
        )}
        {empresa.links.vagas && <li className="etiqueta etiqueta--vagas">Página de vagas</li>}
        {verificadaAtiva(empresa) && <li className="etiqueta etiqueta--verificada">Verificada</li>}
      </ul>
    </article>
  );
}
