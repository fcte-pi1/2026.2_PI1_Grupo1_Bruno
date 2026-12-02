# Registros reais de bancada

Arquivos JSONL recuperados da ESP32 em 01/12/2026. Os nomes das pastas usam
horario UTC, quando o arquivo foi copiado; `ms` nos registros e tempo relativo
ao inicio da execucao, depois da contagem regressiva.

Os arquivos `before_*` preservam a execucao antes da alteracao indicada no nome.
`last_run.jsonl.previous` e a execucao anterior a `last_run.jsonl` na copia.
Nao combinar arquivos diferentes como se fossem um unico percurso.

Cada linha pode ser:

- `event=inicio`: configuracao usada naquela execucao;
- uma amostra com `ms`, `front`, `left`, `right`, `action`, `lp`, `rp` e `pulse_ms`;
- `event=fim`: motivo de encerramento, tempo e numero de amostras.

Distancias estao em centimetros; `null` significa ausencia de leitura valida.
PWM usa escala 0-255 com sinal para o sentido. Uma acao registrada e um comando,
nao prova de deslocamento real. Ausencia de `fim` nao determina a causa da interrupcao.

Na pasta `run-20261201T223027Z`, o arquivo atual termina aos 2391 ms por
`sem_leitura`, com ambas as laterais invalidas. O arquivo anterior tem 35 amostras
ate 16888 ms e nao tem evento final. Esses registros nao provam que todos os testes
pararam pela mesma causa.

Configuracoes historicas podem diferir do firmware atual. Ainda ha relato de
parada definitiva no modo continuo; veja [o estado atual](../firmware/README.md).
