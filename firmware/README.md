# Firmware e ferramentas usados na bancada de dezembro

Este diretorio preserva o trabalho executado na ESP32-S3 N8R2 em 01/12/2026.
E um conjunto separado de `src/firmware/robot`, que permanece no repositorio.
Os arquivos de `autonomo/` correspondem a ultima configuracao gravada na placa.

**Estado em 02/12/2026:** houve movimento real, leitura de tres sensores e
tentativas de recuperacao, mas o usuario ainda relata paradas definitivas.
A causa da ultima parada nao foi determinada. O funcionamento continuo no
labirinto e a capacidade de escapar de toda obstrucao NAO estao validados.

## Conteudo

| Caminho | Finalidade |
| --- | --- |
| `autonomo/` | Navegacao MicroPython por pulsos temporizados, sensores e recuperacao |
| `micropython/` | Scripts individuais de diagnostico, executados em RAM |
| `diagnostico/` | Alternativa Arduino de bancada, compilada mas nao gravada no carrinho |
| `../tools/board_tool.py` | Raw REPL, backup e upload com verificacao SHA256 |
| `../tests/test_maze_*.py` | Testes da logica e do driver com hardware simulado |
| `../diagnostics/` | Registros reais preservados dos ensaios |

## Montagem e orientacao atual

A frente de navegacao e o lado do sensor A, antes chamado de traseiro durante
o rastreamento dos fios. Os nomes dos diagnosticos antigos podem usar a
orientacao anterior; prevalecem os numeros de GPIO e `autonomo/maze_config.py`.

| Funcao na navegacao atual | GPIOs |
| --- | --- |
| Ultrassom frontal A, TRIG/ECHO | 35 / 36 |
| Ultrassom direito C, TRIG/ECHO | 39 / 40 |
| Ultrassom esquerdo D, TRIG/ECHO | 41 / 42 |
| Ultrassom traseiro B, desativado | 37 / 38 |
| Motor esquerdo, avanco/recuo | 18 / 8 |
| Motor direito, avanco/recuo | 16 / 17 |
| Encoders A esquerdo/direito | 14 / 11 |

O canal B nao apresentou leitura confiavel. A, C e D responderam com a bateria
ligada, mas houve oscilacoes e falhas intermitentes. Os ECHO passam pelo conversor
de nivel. O sentido 18/16 foi confirmado pela reducao da distancia frontal;
uma identificacao visual anterior havia levado a configuracao oposta.

Os encoders responderam de forma desigual. O modo ativo usa tempo, nao contagens
nem giros de 90 graus calibrados. `MOTOR_CALIBRATED=True` registra o sentido
observado; `TURN_CALIBRATED=False` continua indicando ausencia de calibracao angular.

## Comportamento da versao preservada

- `AUTO_START=True`: ao ligar, aguarda 5 segundos e inicia.
- `BOOT_RUN_SECONDS=None`: nao encerra normalmente por tempo. Os tres minutos
  solicitados correspondem ao periodo de observacao, nao a um temporizador ativo.
- Mede com os motores parados e filtra tres amostras frontais. Timeout nao e
  interpretado como caminho livre.
- Inicia desvio com frente ate 22 cm; confirma frente de pelo menos 25 cm em
  tres quadros antes de sair da curva. Frente de 35 cm ou mais tem prioridade
  sobre uma lateral mais distante. Ha desvios adicionais por proximidade lateral.
- Limita cada pulso a 150 ms. Avanco usa PWM 150; giro normal 140; giro de
  recuperacao 165. Valores de PWM sao na escala 0-255.
- Recuperacao pausa, recua 120/150/150 ms nas tentativas sucessivas e alterna
  giros. Apos tres tentativas, pausa por seis quadros validos e inicia outro ciclo.
  Esses recuos sao breves porque nao existe leitura traseira confiavel.
- Ausencia do frontal ou de ambas as laterais mantem motores parados e novas
  leituras. Se a falha persistir, o carrinho pode continuar parado indefinidamente.
- Erros inesperados param o programa; reset por watchdog bloqueia novo arranque
  nessa inicializacao. Portanto, retirar o limite de tempo nao eliminou todas as
  causas de parada. Esse e um problema ainda aberto.

## Ferramenta serial

No computador, instale a dependencia em um ambiente Python:

```powershell
python -m pip install -r tools/requirements-bancada.txt
python tools/board_tool.py --port COM3 backup backups/antes-da-gravacao
```

COM3 foi a porta observada nesta bancada; conferir a porta do computador usado.
O backup pode conter configuracoes Wi-Fi e e ignorado pelo Git. Nunca publicar
esses arquivos. A ferramenta faz backup de arquivos, nao da imagem completa da flash.

Exemplo de upload de um arquivo:

```powershell
python tools/board_tool.py --port COM3 put firmware/autonomo/maze_config.py --name maze_config.py --replace
```

O upload verifica SHA256 e preserva a versao anterior na placa. Para uma
instalacao completa, os arquivos de `autonomo/` devem ficar na raiz da ESP32:
`maze_config.py`, `maze_policy.py`, `maze_timed.py`, `maze_log.py`,
`maze_recovery.py`, `maze_robot.py` e, por ultimo, `main.py`.
Use `AUTO_START=False` durante instalacao e verificacao; a versao preservada no
repositorio esta em `True`, conforme o ultimo pedido de teste continuo.

Abrir raw REPL envia Ctrl-C. Se o watchdog ja estava ativo, ele pode reiniciar a
placa logo apos a interrupcao; aguardar a reconexao antes de iniciar uploads.
Nao executar `board_smoke.run('serial')` da versao anterior: GPIO17/18 sao motores
nesta montagem. Scripts de motor em `micropython/` exigem rodas suspensas ou a
preparacao fisica especifica descrita em cada script.

Para testar sem USB: desligar a chave, retirar o cabo, posicionar o carrinho e
religar a bateria. A partida ocorre apos 5 s. A chave interrompe o funcionamento.
As pausas de leitura/recuperacao fazem parte da navegacao.

## Registros e verificacao

`last_run.jsonl` na placa registra configuracao, tempo relativo, distancias,
comando e duracao do pulso. O anterior fica em `last_run.jsonl.previous`.
O registro e limitado a 1200 amostras; o controle continua apos esse limite.
Um desligamento pode deixar o registro sem evento `fim`: isso nao identifica,
sozinho, se houve falta de energia, reset ou desligamento manual.

```powershell
python -m unittest discover -s tests -p 'test_maze_*.py' -v
New-Item -ItemType Directory -Force build/tests
g++ -std=c++11 -Wall -Wextra -pedantic -I tests/fakes tests/diagnostico_test.cpp -o build/tests/diagnostico_test.exe
./build/tests/diagnostico_test.exe
```

`compilar.ps1` usa Arduino CLI em `.tools/arduino-cli/arduino-cli.exe` e o core
`esp32:esp32@3.3.13`. Ele compila apenas a alternativa de diagnostico Arduino;
nao instala MicroPython nem grava firmware. `arduino-cli.yaml` define os caminhos
locais. As ferramentas baixadas e os binarios de compilacao nao sao versionados.

Resultados reproduzidos para esta publicacao ficam em
`../docs/evidencias/bancada-2026-12-02/`. Testes simulados e compilacao nao
comprovam estabilidade eletrica, torque, distancia de frenagem ou autonomia fisica.

O [historico de bancada](../docs/ensaios/2026-12-01/HISTORICO_BANCADA.md) preserva
as configuracoes e hipoteses anteriores. Ele contem estados superados e nao deve
ser usado como instrucoes de montagem ou como prova de que as paradas foram resolvidas.
