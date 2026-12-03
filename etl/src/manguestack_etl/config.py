from typing import Final

PREFEITURA_HOST: Final = "dados.recife.pe.gov.br"
PREFEITURA_API: Final = "https://dados.recife.pe.gov.br/api/3/action/datastore_search"
PREFEITURA_RECURSO: Final = "https://dados.recife.pe.gov.br/api/3/action/resource_show"
PREFEITURA_EMPRESAS_ATIVAS: Final = "6d5e72aa-3f4b-4dc3-817c-0e0305cef538"
PREFEITURA_EMPRESAS_INATIVAS: Final = "e080550e-7238-444b-a821-8f5acfd82df2"
PREFEITURA_CAMPOS: Final = ("cnpj", "cnae", "nome_bairro", "data_abertura_empresa", "data_encerramento")

CNAES_TECNOLOGIA: Final = (
    "6201500",
    "6201501",
    "6201502",
    "6202300",
    "6203100",
    "6204000",
    "6209100",
    "6311900",
    "6312603",
    "6319400",
    "6391700",
    "6399200",
)

BAIRROS_POLO: Final = frozenset({"RECIFE", "SANTO ANTONIO", "BOA VISTA", "SAO JOSE"})

PORTO_DIGITAL_API: Final = (
    "https://pemmecmqvyeidrdisrza.supabase.co/rest/v1/public_startup_embarked_porto_list_view"
)
PORTO_DIGITAL_CAMPOS: Final = (
    "id",
    "name",
    "logo",
    "description",
    "primary_area",
    "secondary_area",
    "company_type",
    "technologies_names_list",
    "website",
)
PORTO_DIGITAL_VARIAVEL_CHAVE: Final = "PORTO_DIGITAL_CHAVE"
PORTO_DIGITAL_LOGOS: Final = "https://pemmecmqvyeidrdisrza.supabase.co/storage/v1/object/public/logos/"

TAMANHO_PAGINA: Final = 500
QUEDA_MAXIMA_DIRETORIO: Final = 0.10
ANO_INICIAL_SERIE: Final = 2000

BRASILAPI_CNPJ: Final = "https://brasilapi.com.br/api/cnpj/v1/"
INTERVALO_BRASILAPI: Final = 1.0
CURADORIA_PADRAO: Final = "../curadoria/empresas.yaml"
CURADORIA_AUTOMATICA_PADRAO: Final = "../curadoria/automatica.yaml"
CURADORIA_IGNORAR_PADRAO: Final = "../curadoria/ignorar.yaml"
CURADORIA_SAUDE_PADRAO: Final = "../curadoria/saude.yaml"
CURADORIA_REGISTRADAS_PADRAO: Final = "../curadoria/registradas.yaml"
CURADORIA_RECUSADAS_PADRAO: Final = "../curadoria/recusadas.txt"
MUDANCA_MAXIMA_EMPRESAS: Final = 0.15
MINIMO_PARA_LIMITE_DE_MUDANCAS: Final = 50
