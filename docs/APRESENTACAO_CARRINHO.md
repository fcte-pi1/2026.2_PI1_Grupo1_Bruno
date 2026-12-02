# Apresentação do carrinho autônomo

## Texto para falar

Nosso projeto é um carrinho autônomo para navegar por um labirinto. O controle
é feito por uma ESP32-S3 programada em MicroPython. Três sensores ultrassônicos
medem as distâncias à frente, à esquerda e à direita. O quarto sensor está
desativado porque não apresentou leituras confiáveis.

O carrinho avança em pequenos pulsos e mede com os motores parados. Enquanto
há mais de 22 cm à frente, mantém o rumo. Ao detectar um obstáculo, compara as
laterais. Os encoders contam o movimento das rodas e permitem estimar a posição
e a orientação. Uma memória em grade registra regiões provavelmente visitadas.
Quando ambos os lados estão livres, o sistema prefere a região menos visitada;
se não há diferença na memória, escolhe o lado com maior espaço.

Durante o giro, ele procura uma abertura frontal de pelo menos 25 cm e exige
três confirmações antes de avançar novamente. Se não consegue progredir no giro
ou fica muito perto de uma parede, tenta recuos curtos e giros alternados.
Após três tentativas, faz uma pausa e começa outro ciclo. Não existe um limite
de duração para a navegação autônoma. Um watchdog reinicia a placa se o programa
travar; a navegação recomeça, com a memória de trajetória zerada.

A memória é uma estimativa, não um mapa perfeito. Patinagem e erros de contagem
podem causar revisitas. Voltar por um caminho conhecido também pode ser necessário
para sair de um beco sem saída. Se falta leitura frontal válida, o carrinho pausa
o movimento e continua medindo.

## Como ligar para apresentar

1. Desligar a bateria e retirar o USB, cortando toda a alimentação.
2. Posicionar o carrinho na pista; a frente é o lado do sensor TRIG 35 / ECHO 36.
3. Ligar a bateria e aguardar cinco segundos para a partida automática.
4. Desligar pela chave ao terminar. Não há parada programada aos três minutos.

Para manutenção, Ctrl-C pelo USB registra uma parada manual que persiste nos
resets. Para liberar novamente, desligar toda a alimentação e religar.

## O que foi verificado e o que falta

- Três sensores responderam em 15 amostras; houve oscilação frontal.
- Avanço de 6 cm informado pelo usuário: 211 contagens esquerdas, 184 direitas.
- Separação das rodas informada: 9 cm. Giro direito observado: aproximadamente
  90 graus para 163/168 contagens; aplicado fator de correção angular inicial.
- 79 testes automatizados locais passaram, incluindo retorno a uma bifurcação
  simulada, preferência pelo ramo menos visitado, limite de memória e recuperação.
- Arquivos gravados com verificação SHA256.
- A versão final com memória não passou por teste físico de navegação no labirinto,
  conforme pedido do usuário para encerrar os testes. Não afirmar que nunca revisita,
  que sempre encontra a saída, que detecta toda colisão ou que nunca pode parar.

## Arquivos principais

- `firmware/autonomo/maze_robot.py`: motores, encoders, sensores e laço principal.
- `firmware/autonomo/maze_timed.py`: avanço e seleção de giro.
- `firmware/autonomo/maze_recovery.py`: tentativas de destravamento.
- `firmware/autonomo/maze_memory.py`: estimativa de pose e memória de visitas.
- `firmware/autonomo/maze_config.py`: pinos, calibração e parâmetros.
