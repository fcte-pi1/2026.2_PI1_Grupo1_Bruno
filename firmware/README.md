# Firmware e ferramentas usados na bancada de dezembro

Este diretorio preserva o trabalho executado na ESP32-S3 N8R2 em 01/12/2026.
E um conjunto separado de `src/firmware/robot`, que permanece no repositorio.
Os arquivos de `autonomo/` correspondem a ultima configuracao gravada na placa.

**Estado final em 02/12/2026:** firmware com avanço reto, recuperação contínua
e memória aproximada de trajetos por encoders. Os 79 testes locais passaram.
A versão final com memória não foi testada andando no labirinto: o usuário pediu
encerrar os testes físicos. Não garante ausência de revisitas nem que escape de
qualquer obstrução. Consulte [o roteiro de apresentação](../docs/APRESENTACAO_CARRINHO.md).

O usuário confirmou anteriormente que o modo de avanço manteve a direção desejada.
Na coleta mais recente, os três sensores ativos responderam nas 15 amostras;
o frontal oscilou mais. O sensor traseiro permanece desativado.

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

O movimento continua comandado por pulsos temporizados. Os encoders agora também
estimam a trajetória: 211/184 contagens em 6 cm observados; separação das rodas
informada de 9 cm; fator angular ajustado de 64,38 graus estimados para cerca de
90 graus observados. Esta é uma calibração inicial, com uma amostra de avanço e
uma de giro direito. O sentido de rotação é inferido pelo comando do motor,
pois usamos somente um canal de cada encoder. Patinagem não é detectada.
`TURN_CALIBRATED=False` refere-se ao controlador antigo por alvo de contagens,
que permanece inativo; não impede o modo temporizado com memória aproximada.

## Comportamento da versao preservada

- `AUTO_START=True`: ao ligar, aguarda 5 segundos e inicia.
- `BOOT_RUN_SECONDS=None`: nao encerra normalmente por tempo. Os tres minutos
  solicitados correspondem ao periodo de observacao, nao a um temporizador ativo.
- Mede com os motores parados e filtra tres amostras frontais. Timeout nao e
  interpretado como caminho livre.
- Politica atual: `straight_until_blocked`. Segue em frente enquanto a leitura
  frontal estiver acima de 22 cm. Laterais mais abertas, proximas ou distancias
  constantes nao iniciam curvas. Diante de obstaculo frontal, escolhe um lado e
  confirma frente de pelo menos 25 cm em tres quadros antes de voltar ao avanco.
  Comando de avanco igual nas duas rodas nao substitui calibracao mecanica de rumo.
- `ROUTE_MEMORY_ENABLED=True`: integra deslocamento e rumo pelos encoders e
  registra entradas em células de 15 cm. Ao precisar virar, se ambas as laterais
  indicarem pelo menos 22 cm livres, prefere a região estimada menos visitada.
  Empates usam a maior distância lateral. Mantém avanço reto com a frente livre.
  Não bloqueia retornos necessários nem as manobras de recuperação.
- A memória vive em RAM, reinicia com a autonomia e retém no máximo 512 células;
  ao atingir esse limite, descarta as mais antigas. Três comandos consecutivos
  sem contagens em uma roda desabilitam somente a memória, mantendo navegação
  por sensores. Não é SLAM nem reconhecimento garantido de locais.
- Limita cada pulso a 150 ms. Avanco usa PWM 150; giro normal 140; giro de
  recuperacao 165. Valores de PWM sao na escala 0-255.
- Recuperacao pausa, recua 120/150/150 ms nas tentativas sucessivas e alterna
  giros. Apos tres tentativas, pausa por dois quadros validos e inicia outro ciclo.
  Esses recuos sao breves porque nao existe leitura traseira confiavel.
- Ausencia de leitura frontal mantem motores parados e novas leituras. Sem
  ecos laterais, pode seguir em frente se o frontal indicar passagem; para
  escolher uma curva ou executar recuperacao precisa de uma lateral valida.
  Se a leitura necessaria nao voltar, pode continuar parado indefinidamente.
- Erros de execucao reiniciam a placa; reset por watchdog retoma a autonomia.
  Watchdog de 5 s e telemetria USB continua desabilitada. Ctrl-C grava uma
  parada manual, preservada em resets e liberada ao desligar toda a alimentacao
  (inclusive USB) e religar. Isso evita movimento durante manutencao.
- Validação: 79 testes locais para a versão final. O ensaio anterior de 30,5 s
  na placa, com motores desabilitados, avaliou a correção do watchdog antes da
  adição da memória. Não valida a navegação física da versão final.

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
`maze_recovery.py`, `maze_memory.py`, `maze_robot.py` e, por ultimo, `main.py`.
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
O registro é limitado a 1200 amostras; o controle continua após esse limite.
A cada dez amostras, enquanto dentro do limite, registra a posição estimada,
o rumo, o número de células lembradas e escolhas influenciadas pela memória.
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
