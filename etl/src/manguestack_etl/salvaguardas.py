from . import config
from .erros import QuedaBrusca


def verificar_queda(atual: int, anterior: int | None, limite: float = config.QUEDA_MAXIMA_DIRETORIO) -> None:
    if not anterior:
        return
    queda = (anterior - atual) / anterior
    if queda > limite:
        raise QuedaBrusca(
            f"O diretório caiu de {anterior} para {atual} empresas ({queda:.0%}). "
            "A publicação foi bloqueada para evitar erro na fonte."
        )
