# analise-bloqueios-sap (projeto didático)

CLI Python offline para calcular idade de registros **fictícios** de bloqueios, agrupar por bloqueador e sinalizar registros. Não consulta SAP e não tenta diagnosticar bloqueios reais.

## Executar

Requer Python 3.9+ e apenas biblioteca padrão. Informe uma referência explícita com fuso horário; a ferramenta não assume relógio local:

```bash
python3 bloqueios.py --arquivo examples/bloqueios.csv --as-of 2026-01-02T12:00:00+00:00
python3 bloqueios.py --arquivo examples/bloqueios.csv --as-of 2026-01-02T12:00:00+00:00 --aviso-horas 2 --critico-horas 6
python3 -m unittest discover -s tests -v
```

CSV UTF-8, cabeçalho exato `id,bloqueador,bloqueado,desde`; `desde` deve ser ISO 8601 com fuso. IDs são únicos; identificadores são tokens de até 80 caracteres. Cada linha é um registro e todas as datas devem ser comparáveis à referência. Idade negativa, fuso ausente, cabeçalho errado, duplicidade e limites negativos ou aviso maior que crítico são erros (CLI retorna 2).

## Regras e limites

`idade_horas = --as-of - desde`. Limites configuráveis: padrão aviso 1h e crítico 4h; cada comparação é inclusiva (`idade >= limite`). Abaixo de aviso = normal; de aviso até antes do crítico = aviso; no crítico ou acima = crítico. Relatório agrega quantidade e idade máxima por bloqueador; idade é arredondada a duas casas apenas na apresentação. Sinais e agregações são heurísticas locais, não SLAs nem recomendações de segurança operacional.

Use apenas dados inventados. Não insira usuários, IDs ou horários de produção, dados pessoais ou informações sigilosas. Projeto pessoal de estudo, feito com apoio de IA, usando nomes e registros fictícios; não é ferramenta oficial SAP nem descrição de trabalho ou atividade real.
