"""Staff and settings screens using the existing management shell."""
import reflex as rx
from farmacia.admin_state import AdministrationState as S


def field(label, control):
    return rx.vstack(rx.text(label, font_weight='600', color='#334155'), control,
                     align_items='stretch', width='100%', spacing='2')


def feedback():
    return rx.vstack(
        rx.cond(S.error != '', rx.text(S.error, role='alert', color='#b91c1c')),
        rx.cond(S.notice != '', rx.text(S.notice, role='status', color='#166534')),
        width='100%', align_items='stretch')


def section(title, *children):
    return rx.vstack(rx.heading(title, as_='h2', size='4', color='#1f2c39'), *children,
        width='100%', align_items='stretch', spacing='4', padding=['1rem','1.5rem'],
        background='white', border='1px solid #e2e8f0', border_radius='12px')


def employees_page():
    from farmacia.farmacia import management_page_shell
    editor = rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(rx.cond(S.editing_id > 0, 'Editar funcionário', 'Cadastrar funcionário')),
            rx.dialog.description('O acesso depende de aprovação. A senha é definida pelo próprio funcionário em Recuperar senha.'),
            rx.vstack(
                feedback(),
                rx.cond(S.employee_conflict, rx.vstack(
                    rx.text('O cadastro mudou. Carregar a versão atual substitui os dados deste formulário.', color='#92400e'),
                    rx.button('Carregar versão atual', on_click=S.reload_employee, disabled=S.busy, variant='outline'),
                    align_items='stretch')),
                field('Nome', rx.input(value=S.employee_name, on_change=S.set_employee_name, max_length=120, aria_label='Nome do funcionário', disabled=S.busy)),
                field('E-mail', rx.input(value=S.employee_email, on_change=S.set_employee_email, type='email', aria_label='E-mail do funcionário', disabled=(S.editing_id > 0) | S.busy)),
                field('Perfil', rx.select(['operador','administrador'], value=S.employee_role, on_change=S.set_employee_role, disabled=S.busy, custom_attrs={'aria-label': 'Perfil do funcionário'})),
                rx.cond(S.editing_id > 0, field('Estado do acesso', rx.select(['pendente','ativo','inativo'], value=S.employee_status, on_change=S.set_employee_status, disabled=S.busy, custom_attrs={'aria-label': 'Estado do acesso do funcionário'}))),
                rx.hstack(rx.button('Cancelar', on_click=S.close_editor, variant='outline', disabled=S.busy),
                          rx.button('Salvar funcionário', on_click=S.request_save_employee, loading=S.busy, disabled=S.busy | S.employee_conflict), justify='end', flex_wrap='wrap'),
                spacing='4', align_items='stretch', padding_top='1rem'),
            max_width='480px', max_height='90dvh', overflow_y='auto'),
        open=S.show_editor, on_open_change=S.set_show_editor)
    confirmation = rx.alert_dialog.root(rx.alert_dialog.content(
        rx.alert_dialog.title('Confirmar alteração de acesso'),
        rx.alert_dialog.description('Você está alterando o cadastro de ', S.employee_name,
                                    '. Perfil: ', S.employee_role, '. Estado: ', S.employee_status,
                                    '. A alteração será aplicada às próximas operações.'),
        rx.hstack(rx.button('Voltar', on_click=S.set_show_confirmation(False), variant='outline', disabled=S.busy),
                  rx.button('Confirmar alteração', on_click=S.save_employee, loading=S.busy, disabled=S.busy),
                  justify='end', margin_top='1rem', flex_wrap='wrap')), open=S.show_confirmation, on_open_change=S.set_show_confirmation)

    def row(employee):
        return rx.flex(
            rx.vstack(rx.text(employee['name'], font_weight='600'), rx.text(employee['email'], color='#475569', overflow_wrap='anywhere'), spacing='1', align_items='start', flex='1', min_width='0'),
            rx.hstack(
                rx.text(employee['perfil'], color='#334155'),
                rx.badge(employee['status_funcionario'], color_scheme=rx.cond(employee['status_funcionario'] == 'ativo', 'green', rx.cond(employee['status_funcionario'] == 'pendente', 'amber', 'gray'))),
                rx.button('Editar', aria_label=f"Editar funcionário {employee['name']}", on_click=S.edit_employee(employee['id']), variant='outline', disabled=S.busy),
                align_items='center', flex_wrap='wrap', justify='between', gap='0.75rem'),
            width='100%', flex_direction=['column', 'column', 'row'], gap='0.75rem',
            align_items=['stretch', 'stretch', 'center'], padding_y='1rem', border_bottom='1px solid #e2e8f0')

    content = rx.vstack(feedback(),
        rx.cond(S.busy, rx.text('Consultando funcionários…', role='status', color='#475569')),
        rx.cond(S.ready & S.can_admin,
            rx.vstack(
                rx.hstack(rx.text('Gerencie os acessos e preserve o histórico de cada funcionário.', color='#475569'), rx.spacer(),
                          rx.button('Cadastrar funcionário', on_click=S.create_employee, disabled=S.busy), width='100%', flex_wrap='wrap'),
                section('Buscar funcionários',
                    rx.hstack(rx.input(placeholder='Nome ou e-mail', aria_label='Pesquisar funcionários', value=S.query, on_change=S.change_query, max_length=120, width='100%'),
                              rx.button('Buscar', on_click=S.search, disabled=S.busy), width='100%'),
                    rx.flex(field('Perfil', rx.select(['Todos os perfis','operador','administrador'], value=S.role_filter, on_change=S.change_role_filter, disabled=S.busy, custom_attrs={'aria-label': 'Filtrar por perfil'})),
                            field('Estado', rx.select(['Todos os estados','pendente','ativo','inativo'], value=S.status_filter, on_change=S.change_status_filter, disabled=S.busy, custom_attrs={'aria-label': 'Filtrar por estado'})),
                            gap='1rem', flex_direction=['column','row']),
                    rx.button('Limpar filtros', on_click=S.clear_filters, variant='outline', disabled=S.busy, align_self='start')),
                section('Equipe',
                    rx.text(S.total, ' funcionários encontrados', color='#475569'),
                    rx.foreach(S.rows, row),
                    rx.cond((S.rows.length() == 0) & ~S.busy, rx.text('Nenhum funcionário encontrado. Limpe os filtros ou cadastre um funcionário.', color='#475569')),
                    rx.hstack(rx.button('Anterior', on_click=S.change_page(-1), disabled=(S.page <= 1) | S.busy, variant='outline'),
                              rx.text('Página ', S.page),
                              rx.button('Próxima', on_click=S.change_page(1), disabled=(S.next_page == 0) | S.busy, variant='outline'), align_items='center', flex_wrap='wrap')),
                width='100%', spacing='5', align_items='stretch'),
            rx.button('Tentar novamente', on_click=S.load_employees, disabled=S.busy, variant='outline')),
        editor, confirmation, width='100%', spacing='4', align_items='stretch')
    return management_page_shell('employees','Funcionários',content)


def settings_page():
    from farmacia.farmacia import management_page_shell
    discard = rx.alert_dialog.root(rx.alert_dialog.content(
        rx.alert_dialog.title('Descartar alterações?'),
        rx.alert_dialog.description('Os campos voltarão à última versão carregada.'),
        rx.hstack(rx.button('Continuar editando', on_click=S.cancel_discard, variant='outline'),
                  rx.button('Descartar alterações', on_click=S.discard), justify='end', margin_top='1rem')),
        open=S.show_discard)
    content = rx.vstack(feedback(),
        rx.cond(S.busy, rx.text('Consultando configurações…', role='status', color='#475569')),
        rx.cond(S.ready,
            rx.vstack(
                section('Minha conta',
                    field('Nome', rx.input(value=S.own_name, on_change=S.change_own_name, aria_label='Seu nome', max_length=120, disabled=S.busy)),
                    rx.text('E-mail: ', S.profile.get('email',''), color='#475569'),
                    rx.text('Perfil: ', S.profile.get('perfil',''), ' · Estado: ', S.profile.get('status_funcionario',''), color='#475569'),
                    rx.hstack(rx.button('Salvar nome', on_click=S.save_profile, loading=S.busy, disabled=S.busy | ~S.profile_dirty),
                              rx.link('Recuperar senha', href='/recuperar-senha', color='#166534', text_decoration='underline'), align_items='center', flex_wrap='wrap')),
                rx.cond(S.can_admin, rx.vstack(
                    section('Dados da loja',
                        rx.cond(~S.shop_configured, rx.text('A loja ainda não foi configurada. Preencha os dados para iniciar.', color='#475569')),
                        field('Nome de exibição', rx.input(value=S.shop_name, on_change=S.change_shop_name, max_length=120, aria_label='Nome da loja', disabled=S.busy)),
                        field('Telefone comercial (opcional)', rx.input(value=S.shop_phone, on_change=S.change_shop_phone, max_length=20, aria_label='Telefone da loja', disabled=S.busy)),
                        field('Endereço comercial (opcional)', rx.text_area(value=S.shop_address, on_change=S.change_shop_address, max_length=300, aria_label='Endereço da loja', disabled=S.busy)),
                        rx.button('Salvar dados da loja', on_click=S.save_shop, loading=S.busy, disabled=S.busy | ~S.shop_dirty, align_self='start')),
                    section('Integrações e regras atuais',
                        rx.text('Desconto: 14% para cliente cadastrado elegível, sem valor mínimo.', color='#334155'),
                        rx.text('Pagamentos em Sandbox. Produção aguarda homologação.', color='#475569'),
                        rx.button('Verificar conexão', on_click=S.check_integrations, loading=S.busy, disabled=S.busy, variant='outline', align_self='start'),
                        rx.cond(S.integration_status != {}, rx.vstack(
                            rx.text('Xano: ', S.integration_status.get('xano','')),
                            rx.text('Asaas: ', S.integration_status.get('asaas','')),
                            rx.text('Ambiente: ', S.integration_status.get('ambiente','')),
                            rx.text('Verificado em: ', S.integration_status.get('verificado_em','')),
                            rx.text(S.integration_status.get('observacao',''), color='#475569'), align_items='stretch', role='status'))),
                    width='100%', spacing='5', align_items='stretch')),
                rx.hstack(rx.button('Descartar alterações', on_click=S.request_discard, disabled=S.busy | ~(S.profile_dirty | S.shop_dirty), variant='outline'),
                          rx.button('Recarregar', on_click=S.load_settings, disabled=S.busy | S.profile_dirty | S.shop_dirty, variant='outline'), flex_wrap='wrap'),
                width='100%', spacing='5', align_items='stretch'),
            rx.button('Tentar novamente', on_click=S.load_settings, disabled=S.busy, variant='outline')),
        discard, width='100%', spacing='4', align_items='stretch')
    return management_page_shell('settings','Configurações',content)
