"""Sanitized server-side client for staff and application settings."""
from typing import Any
from farmacia import xano


class AdministrationError(ValueError):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def staff(data: Any) -> dict:
    if not isinstance(data, dict) or type(data.get('id')) is not int or data['id'] < 1:
        raise AdministrationError('O servidor retornou uma identidade inválida.')
    if data.get('perfil') not in {'administrador', 'operador'} or data.get('status_funcionario') not in {'ativo', 'pendente', 'inativo'}:
        raise AdministrationError('Seu acesso funcional ainda não foi configurado.')
    if type(data.get('versao')) is not int or data['versao'] < 0:
        raise AdministrationError('O cadastro não contém uma versão válida.')
    if not all(isinstance(data.get(key), str) and data[key].strip() for key in ('name', 'email')):
        raise AdministrationError('O cadastro não contém nome e e-mail válidos.')
    return {key: data.get(key) for key in ('id','name','email','perfil','status_funcionario','versao','updated_at')}


def staff_page(data: Any, page: int) -> tuple[list[dict], int, int]:
    """Validate the complete page before replacing any visible records."""
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        raise AdministrationError('A listagem de funcionários é inválida.')
    total, current, following = data.get('total'), data.get('page'), data.get('next_page')
    if (type(total) is not int or total < 0 or type(current) is not int or current != page
            or len(data['items']) > 20 or len(data['items']) > total
            or (following is not None and (type(following) is not int or following != page + 1))):
        raise AdministrationError('A paginação retornada é inválida.')
    rows = [staff(row) for row in data['items']]
    if len({row['id'] for row in rows}) != len(rows):
        raise AdministrationError('A listagem contém funcionários duplicados.')
    return rows, total, following or 0


async def call(token: str, method: str, endpoint: str, *, payload=None, params=None):
    if not token:
        raise AdministrationError('Entre novamente para continuar.', 401)
    response = await xano.request(method, endpoint, auth_token=token,
                                  base_url=xano.XANO_PHARMACY_API_URL, payload=payload, params=params)
    data = xano.response_data(response)
    if response.status_code not in (200, 201):
        messages = {401:'Sua sessão expirou. Entre novamente.',403:'Seu perfil não permite esta operação.',
                    404:'Recurso indisponível. Confira a publicação dos contratos no Xano.',
                    409:'Os dados foram alterados ou já existem. Recarregue e confira antes de salvar.',
                    429:'Muitas consultas. Aguarde alguns instantes antes de tentar novamente.'}
        if response.status_code == 409 and isinstance(data, dict) and data.get('message') in {
            'Mantenha pelo menos um administrador ativo.',
            'Este cadastro foi alterado. Recarregue antes de salvar.',
            'Este e-mail já está cadastrado.',
            'Chave já utilizada com outros dados.',
        }:
            raise AdministrationError(data['message'], 409)
        raise AdministrationError(messages.get(response.status_code, 'Não foi possível concluir a operação. Confira os dados e tente novamente.'), response.status_code)
    if not isinstance(data, dict):
        raise AdministrationError('O servidor retornou dados inválidos.')
    return data


async def identity(token: str) -> dict:
    data = await call(token, 'GET', '/me')
    result = staff(data)
    name = data.get('loja_nome')
    # Optional display data must never broaden the public staff projection.
    result['loja_nome'] = (' '.join(''.join(char for char in name if char.isprintable() or char.isspace()).split())[:120]
                           if isinstance(name, str) else '')
    return result


def store(data: Any) -> dict:
    if not isinstance(data, dict) or type(data.get('versao')) is not int or data['versao'] < 0:
        raise AdministrationError('Configuração da loja inválida.')
    if not all(isinstance(data.get(key), str) for key in ('nome_exibicao','telefone','endereco')):
        raise AdministrationError('Configuração da loja inválida.')
    return {key: data.get(key) for key in ('nome_exibicao','telefone','endereco','versao','status')}
