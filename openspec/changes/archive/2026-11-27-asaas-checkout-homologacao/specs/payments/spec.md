## ADDED Requirements

### Requirement: Registrar execução da conciliação administrativa

A rotina administrativa MUST percorrer todas as páginas e produzir relatório com início, fim, pedidos e resultado de comparação. MUST usar apenas consultas e MUST NOT registrar tokens ou conteúdo bruto do provedor. Falha de rede ou paginação MUST produzir resultado incompleto.

#### Scenario: Perda de rede durante a rotina

- **WHEN** uma consulta falha após pedidos já terem sido processados
- **THEN** o relatório preserva os identificadores já consultados e sinaliza execução incompleta
- **AND** nenhuma cobrança, estorno ou reserva é alterada

#### Scenario: Divergência financeira

- **WHEN** a comparação retorna manual_review ou unavailable
- **THEN** o relatório exige revisão e não declara todos os pedidos conciliados
