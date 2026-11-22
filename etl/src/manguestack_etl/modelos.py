from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class RegistroEmpresa:
    cnpj: str
    cnae: str
    bairro: str
    abertura: date | None
    encerramento: date | None


@dataclass(frozen=True, slots=True)
class Embarcada:
    id: int
    nome: str
    logo: str | None
    descricao: str
    area_principal: str
    area_secundaria: str | None
    tipo: str
    tecnologias: tuple[str, ...] = ()
    site: str | None = None


@dataclass(frozen=True, slots=True)
class Fonte:
    nome: str
    url: str
    coletado_em: str
    licenca: str | None = None
