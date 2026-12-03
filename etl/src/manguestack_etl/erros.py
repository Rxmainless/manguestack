class ErroPipeline(RuntimeError):
    pass


class ErroFonte(ErroPipeline):
    pass


class DadoPessoalEncontrado(ErroPipeline):
    pass


class QuedaBrusca(ErroPipeline):
    pass


class ErroCuradoria(ErroPipeline):
    pass


class MudancaBrusca(ErroPipeline):
    pass
